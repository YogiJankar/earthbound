"""Phase 2 Game Engine services: proximity, anti-cheat risk scoring, XP ledger, and achievements."""

from __future__ import annotations

import hashlib
import math
from datetime import datetime, timezone
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.core.security import approximate_coord
from app.db.models import (
    Achievement,
    AuditLog,
    GeoCheckIn,
    Location,
    Mission,
    MissionAttempt,
    MissionCompletion,
    MissionStage,
    StageSubmission,
    User,
    UserAchievement,
    XpTransaction,
)

MAX_PLAUSIBLE_SPEED_KMH = 180.0
XP_PER_LEVEL = 500


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_answer(value: str) -> str:
    return " ".join(value.strip().lower().split())


def append_risk_flag(attempt: MissionAttempt, flag: str, user: User, delta_score: float = 10.0) -> None:
    flags = list(attempt.risk_flags or [])
    if flag not in flags:
        flags.append(flag)
        attempt.risk_flags = flags
        user.stats.risk_score = round((user.stats.risk_score or 0.0) + delta_score, 2)


def check_travel_velocity(
    db: Session,
    user: User,
    attempt: MissionAttempt,
    lat: float,
    lng: float,
) -> Tuple[List[str], float | None]:
    """Check if the user moved implausibly fast since their last check-in."""
    last = (
        db.query(GeoCheckIn)
        .filter(GeoCheckIn.user_id == user.id)
        .order_by(GeoCheckIn.created_at.desc())
        .first()
    )
    if not last:
        return [], None

    now = datetime.now(timezone.utc)
    last_ts = last.created_at.replace(tzinfo=timezone.utc) if last.created_at.tzinfo is None else last.created_at
    elapsed_hours = max((now - last_ts).total_seconds(), 1.0) / 3600.0
    moved_m = haversine_meters(last.check_lat, last.check_lng, lat, lng)
    moved_km = moved_m / 1000.0

    # Ignore tiny jitter under 1.5 km to prevent false positives on noisy mobile GPS
    if moved_km < 1.5:
        return [], round(moved_km / elapsed_hours, 1)

    speed_kmh = round(moved_km / elapsed_hours, 1)
    if speed_kmh > MAX_PLAUSIBLE_SPEED_KMH:
        flag = f"impossible_travel_speed:{speed_kmh}kmh"
        append_risk_flag(attempt, flag, user, delta_score=15.0)
        return [flag], speed_kmh
    return [], speed_kmh


def record_geo_checkin(
    db: Session,
    user: User,
    mission_id: str,
    lat: float,
    lng: float,
    distance_to_target_m: float,
    is_dev_simulated: bool,
) -> GeoCheckIn:
    row = GeoCheckIn(
        user_id=user.id,
        mission_id=mission_id,
        check_lat=approximate_coord(lat) or lat,
        check_lng=approximate_coord(lng) or lng,
        distance_to_target_m=distance_to_target_m,
        is_dev_simulated=is_dev_simulated,
    )
    db.add(row)
    return row


def award_xp(
    db: Session,
    user: User,
    amount: int,
    reason: str,
    reference_type: str | None = None,
    reference_id: str | None = None,
) -> XpTransaction:
    tx = XpTransaction(
        user_id=user.id,
        amount=amount,
        reason=reason,
        reference_type=reference_type,
        reference_id=reference_id,
    )
    db.add(tx)
    user.stats.total_xp = (user.stats.total_xp or 0) + amount
    user.stats.level = max(1, (user.stats.total_xp // XP_PER_LEVEL) + 1)
    return tx


def unlock_achievement(db: Session, user: User, slug: str) -> dict | None:
    ach = db.query(Achievement).filter(Achievement.slug == slug).first()
    if not ach:
        return None
    exists = (
        db.query(UserAchievement)
        .filter(UserAchievement.user_id == user.id, UserAchievement.achievement_id == ach.id)
        .first()
    )
    if exists:
        return None
    db.add(UserAchievement(user_id=user.id, achievement_id=ach.id))
    award_xp(db, user, ach.xp_bonus, f"Achievement unlocked: {ach.title}", "achievement", ach.id)
    return {"slug": ach.slug, "title": ach.title, "xp_bonus": ach.xp_bonus}


def evaluate_achievements(db: Session, user: User) -> List[dict]:
    unlocked: List[dict] = []

    # 1. Zone Scout: at least 1 accepted mission
    accepted_count = db.query(MissionAttempt).filter(MissionAttempt.user_id == user.id).count()
    if accepted_count >= 1:
        res = unlock_achievement(db, user, "zone-scout")
        if res:
            unlocked.append(res)

    # 2. Safe Pathfinder: safety acknowledged on 3+ attempts
    safe_ack_count = (
        db.query(MissionAttempt)
        .filter(MissionAttempt.user_id == user.id, MissionAttempt.safety_acknowledged.is_(True))
        .count()
    )
    if safe_ack_count >= 3:
        res = unlock_achievement(db, user, "safety-first")
        if res:
            unlocked.append(res)

    # 3. Mumbai Pioneer: completed missions across Marine Drive, Fort, and Bandra
    completed_zones = set()
    completions = db.query(MissionCompletion).filter(MissionCompletion.user_id == user.id).all()
    for comp in completions:
        mission = db.query(Mission).filter(Mission.id == comp.mission_id).first()
        if mission and mission.location_id:
            loc = db.query(Location).filter(Location.id == mission.location_id).first()
            if loc:
                completed_zones.add(loc.zone_name)
    if {"Marine Drive", "Fort", "Bandra"}.issubset(completed_zones):
        res = unlock_achievement(db, user, "mumbai-pioneer")
        if res:
            unlocked.append(res)

    return unlocked


def finalize_mission_if_ready(db: Session, user: User, mission: Mission, attempt: MissionAttempt) -> dict:
    """Complete a mission once every stage is verified. Hold for manual review if any stage is pending_review."""
    existing_comp = (
        db.query(MissionCompletion).filter(MissionCompletion.attempt_id == attempt.id).first()
    )
    if existing_comp:
        return {
            "attempt_status": "verified",
            "completed": True,
            "xp_awarded": 0,
            "unlocked_achievements": [],
            "message": "Mission already completed and verified.",
        }

    stages = (
        db.query(MissionStage)
        .filter(MissionStage.mission_id == mission.id)
        .order_by(MissionStage.stage_order)
        .all()
    )
    subs = (
        db.query(StageSubmission)
        .filter(StageSubmission.attempt_id == attempt.id)
        .all()
    )
    sub_map = {s.stage_id: s for s in subs}

    all_submitted = all(st.id in sub_map for st in stages)
    if not all_submitted:
        attempt.status = "in_progress"
        return {
            "attempt_status": "in_progress",
            "completed": False,
            "xp_awarded": 0,
            "unlocked_achievements": [],
            "message": "Stage recorded. Complete remaining stages to finish the mission.",
        }

    any_pending = any(sub_map[st.id].status == "pending_review" for st in stages)
    any_rejected = any(sub_map[st.id].status == "rejected" for st in stages)
    now = datetime.now(timezone.utc)

    if any_rejected:
        attempt.status = "in_progress"
        return {
            "attempt_status": "in_progress",
            "completed": False,
            "xp_awarded": 0,
            "unlocked_achievements": [],
            "message": "One or more stages need resubmission before completion.",
        }

    if any_pending:
        attempt.status = "pending_review"
        attempt.submitted_at = now
        return {
            "attempt_status": "pending_review",
            "completed": False,
            "xp_awarded": 0,
            "unlocked_achievements": [],
            "message": "All stages submitted! Pending human moderation review before XP is awarded.",
        }

    # Verify & Award XP (idempotent via unique attempt_id constraint)
    attempt.status = "verified"
    attempt.submitted_at = attempt.submitted_at or now
    attempt.completed_at = now

    comp = MissionCompletion(
        attempt_id=attempt.id,
        mission_id=mission.id,
        user_id=user.id,
        xp_awarded=mission.reward_xp,
        verified_at=now,
    )
    db.add(comp)
    user.stats.missions_completed = (user.stats.missions_completed or 0) + 1
    user.stats.discoveries_count = (user.stats.discoveries_count or 0) + 1
    if user.stats.cities_explored == 0:
        user.stats.cities_explored = 1
    if user.stats.current_streak_days == 0:
        user.stats.current_streak_days = 1
        user.stats.longest_streak_days = max(user.stats.longest_streak_days or 0, 1)

    award_xp(db, user, mission.reward_xp, f"Mission completed: {mission.title}", "mission", mission.id)
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="mission.completed",
            resource_type="mission",
            resource_id=mission.id,
            metadata_json={"xp_awarded": mission.reward_xp, "risk_flags": attempt.risk_flags},
        )
    )
    db.flush()
    unlocked = evaluate_achievements(db, user)

    return {
        "attempt_status": "verified",
        "completed": True,
        "xp_awarded": mission.reward_xp,
        "unlocked_achievements": unlocked,
        "message": f"Mission verified! +{mission.reward_xp} XP awarded.",
    }
