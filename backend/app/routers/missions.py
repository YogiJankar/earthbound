"""Missions router (Phase 2 Game Engine): discovery, templates, stages, proximity check-in, evidence, and anti-cheat."""

from __future__ import annotations

import base64
import math
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user, get_optional_user
from app.db.database import get_db
from app.db.models import (
    AuditLog,
    Evidence,
    Mission,
    MissionAttempt,
    MissionStage,
    MissionTemplate,
    StageSubmission,
    User,
)
from app.schemas.api import MissionOut
from app.services.game_engine import (
    append_risk_flag,
    check_travel_velocity,
    evaluate_achievements,
    finalize_mission_if_ready,
    haversine_meters,
    normalize_answer,
    record_geo_checkin,
    sha256_text,
)

router = APIRouter(prefix="/missions", tags=["missions"])

ALLOWED_IMAGE_PREFIXES = (
    "data:image/jpeg;base64,",
    "data:image/png;base64,",
    "data:image/webp;base64,",
)


class StageSubmitRequest(BaseModel):
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)
    is_dev_simulated: bool = False
    answer: Optional[str] = Field(default=None, max_length=200)
    qr_code: Optional[str] = Field(default=None, max_length=200)
    image_data_url: Optional[str] = Field(default=None, max_length=1_500_000)
    caption: Optional[str] = Field(default=None, max_length=280)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    return round(haversine_meters(lat1, lon1, lat2, lon2) / 1000.0, 2)


def _to_mission_out(m: Mission, lat: float | None, lng: float | None, attempt_status: str | None) -> MissionOut:
    dist = None
    if lat is not None and lng is not None and m.location is not None:
        dist = _haversine_km(lat, lng, m.location.lat, m.location.lng)
    return MissionOut(
        id=m.id,
        title=m.title,
        description=m.description,
        category=m.category,
        difficulty=m.difficulty,
        estimated_minutes=m.estimated_minutes,
        reward_xp=m.reward_xp,
        verification_method=m.verification_method,
        safety_guidance=m.safety_guidance,
        instructions=m.instructions,
        completion_conditions=m.completion_conditions,
        status=m.status,
        is_sponsored=m.is_sponsored,
        sponsor_name=m.sponsor_name,
        is_daily=m.is_daily,
        expires_at=m.expires_at,
        data_origin=m.data_origin,
        location=m.location,
        distance_km=dist,
        attempt_status=attempt_status,
    )


@router.get("/templates")
def list_templates(db: Session = Depends(get_db)):
    rows = db.query(MissionTemplate).filter(MissionTemplate.is_active.is_(True)).all()
    return [
        {
            "id": t.id,
            "slug": t.slug,
            "name": t.name,
            "verification_type": t.verification_type,
            "description": t.description,
            "config_schema": t.config_schema,
        }
        for t in rows
    ]


@router.get("", response_model=List[MissionOut])
def list_missions(
    category: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    sponsored_only: bool = Query(default=False),
    search: Optional[str] = Query(default=None, max_length=100),
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lng: Optional[float] = Query(default=None, ge=-180, le=180),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(Mission)
    if category and category.lower() != "all":
        q = q.filter(Mission.category.ilike(category))
    if difficulty and difficulty.lower() != "all":
        q = q.filter(Mission.difficulty.ilike(difficulty))
    if sponsored_only:
        q = q.filter(Mission.is_sponsored.is_(True))
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter(Mission.title.ilike(pattern) | Mission.description.ilike(pattern))

    missions = q.order_by(Mission.is_daily.desc(), Mission.reward_xp.asc()).all()
    attempt_map: dict[str, str] = {}
    if user:
        attempts = db.query(MissionAttempt).filter(MissionAttempt.user_id == user.id).all()
        attempt_map = {a.mission_id: a.status for a in attempts}

    out = [_to_mission_out(m, lat, lng, attempt_map.get(m.id)) for m in missions]
    if lat is not None and lng is not None:
        out.sort(key=lambda x: x.distance_km if x.distance_km is not None else 99999.0)
    return out


@router.get("/{mission_id}", response_model=MissionOut)
def get_mission(
    mission_id: str,
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lng: Optional[float] = Query(default=None, ge=-180, le=180),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    mission = db.query(Mission).filter(Mission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")
    attempt_status = None
    if user:
        attempt = (
            db.query(MissionAttempt)
            .filter(MissionAttempt.mission_id == mission.id, MissionAttempt.user_id == user.id)
            .first()
        )
        attempt_status = attempt.status if attempt else None
    return _to_mission_out(mission, lat, lng, attempt_status)


@router.post("/{mission_id}/accept", status_code=status.HTTP_201_CREATED)
def accept_mission(
    mission_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mission = db.query(Mission).filter(Mission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    if mission.location and mission.location.is_exclusion_zone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Safety block: missions inside restricted exclusion zones cannot be accepted.",
        )

    existing = (
        db.query(MissionAttempt)
        .filter(MissionAttempt.mission_id == mission.id, MissionAttempt.user_id == user.id)
        .first()
    )
    if existing:
        return {
            "message": "Mission already accepted.",
            "attempt_id": existing.id,
            "status": existing.status,
            "unlocked_achievements": [],
        }

    attempt = MissionAttempt(mission_id=mission.id, user_id=user.id, status="accepted")
    db.add(attempt)
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="mission.accepted",
            resource_type="mission",
            resource_id=mission.id,
        )
    )
    db.flush()
    unlocked = evaluate_achievements(db, user)
    db.commit()
    db.refresh(attempt)
    return {
        "message": "Mission accepted! Open the Mission Runner to check in and complete stages.",
        "attempt_id": attempt.id,
        "status": attempt.status,
        "unlocked_achievements": unlocked,
    }


@router.post("/{mission_id}/acknowledge-safety")
def acknowledge_safety(
    mission_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    attempt = (
        db.query(MissionAttempt)
        .filter(MissionAttempt.mission_id == mission_id, MissionAttempt.user_id == user.id)
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Accept the mission first.")
    attempt.safety_acknowledged = True
    db.flush()
    unlocked = evaluate_achievements(db, user)
    db.commit()
    return {"safety_acknowledged": True, "unlocked_achievements": unlocked}


@router.get("/{mission_id}/stages")
def get_mission_stages(
    mission_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    mission = db.query(Mission).filter(Mission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    attempt = (
        db.query(MissionAttempt)
        .filter(MissionAttempt.mission_id == mission.id, MissionAttempt.user_id == user.id)
        .first()
    )
    sub_map: dict[str, StageSubmission] = {}
    if attempt:
        subs = db.query(StageSubmission).filter(StageSubmission.attempt_id == attempt.id).all()
        sub_map = {s.stage_id: s for s in subs}

    stages = (
        db.query(MissionStage)
        .filter(MissionStage.mission_id == mission.id)
        .order_by(MissionStage.stage_order)
        .all()
    )

    out_stages = []
    for st in stages:
        cfg = st.config_json or {}
        public_cfg = {}
        if "options" in cfg:
            public_cfg["options"] = cfg["options"]
        if "allowed_types" in cfg:
            public_cfg["allowed_types"] = cfg["allowed_types"]
        # Only expose dev demo hints inside development/test mode
        if settings.is_dev and "dev_demo_answer" in cfg:
            public_cfg["dev_demo_hint"] = cfg["dev_demo_answer"]

        sub = sub_map.get(st.id)
        out_stages.append(
            {
                "id": st.id,
                "stage_order": st.stage_order,
                "title": st.title,
                "prompt_text": st.prompt_text,
                "hint_text": st.hint_text,
                "verification_type": st.verification_type,
                "requires_manual_review": st.requires_manual_review,
                "config": public_cfg,
                "submission": {
                    "status": sub.status,
                    "distance_m": sub.distance_m,
                    "feedback": sub.feedback,
                    "risk_flags": sub.risk_flags,
                    "submitted_at": sub.submitted_at,
                }
                if sub
                else None,
            }
        )

    return {
        "mission_id": mission.id,
        "mission_title": mission.title,
        "reward_xp": mission.reward_xp,
        "high_value_notice": mission.reward_xp >= 300 or any(s.requires_manual_review for s in stages),
        "attempt": {
            "id": attempt.id,
            "status": attempt.status,
            "safety_acknowledged": attempt.safety_acknowledged,
            "risk_flags": attempt.risk_flags,
            "accepted_at": attempt.accepted_at,
            "completed_at": attempt.completed_at,
        }
        if attempt
        else None,
        "target_location": {
            "name": mission.location.name,
            "zone_name": mission.location.zone_name,
            "lat": mission.location.lat,
            "lng": mission.location.lng,
            "proximity_radius_m": mission.location.proximity_radius_m,
        }
        if mission.location
        else None,
        "stages": out_stages,
        "dev_simulation_enabled": settings.is_dev,
    }


@router.post("/{mission_id}/stages/{stage_id}/submit")
def submit_stage(
    mission_id: str,
    stage_id: str,
    payload: StageSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    mission = db.query(Mission).filter(Mission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    if mission.location and mission.location.is_exclusion_zone:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Exclusion zone mission cannot be played.")

    attempt = (
        db.query(MissionAttempt)
        .filter(MissionAttempt.mission_id == mission.id, MissionAttempt.user_id == user.id)
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Accept this mission before submitting stages.")

    if attempt.status == "verified":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This mission is already verified and completed.")

    stage = (
        db.query(MissionStage)
        .filter(MissionStage.id == stage_id, MissionStage.mission_id == mission.id)
        .first()
    )
    if not stage:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission stage not found.")

    existing_sub = (
        db.query(StageSubmission)
        .filter(StageSubmission.attempt_id == attempt.id, StageSubmission.stage_id == stage.id)
        .first()
    )
    if existing_sub and existing_sub.status == "verified":
        return {"stage_status": "verified", "feedback": "Stage already verified.", "completed": False, "unlocked_achievements": []}

    vtype = stage.verification_type
    cfg = stage.config_json or {}
    stage_risk_flags: list[str] = []
    distance_m: float | None = None
    sub_status = "verified"
    feedback = "Stage verified!"
    ev_type = "text"
    ev_ref = ""
    ev_hash: str | None = None

    # ---------- 1. GPS PROXIMITY VALIDATION ----------
    if vtype == "geo_proximity":
        if payload.is_dev_simulated and not settings.is_dev:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Simulated proximity is disabled in production.")
        if payload.lat is None or payload.lng is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Coordinates are required for proximity check-in.")
        if not mission.location:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mission has no target location.")

        distance_m = haversine_meters(payload.lat, payload.lng, mission.location.lat, mission.location.lng)
        radius = mission.location.proximity_radius_m

        # Impossible travel velocity anti-cheat check
        vel_flags, _speed = check_travel_velocity(db, user, attempt, payload.lat, payload.lng)
        stage_risk_flags.extend(vel_flags)

        if distance_m > radius:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"You are {math.ceil(distance_m)}m away. Move safely within {radius}m of the public zone marker to check in.",
            )

        record_geo_checkin(db, user, mission.id, payload.lat, payload.lng, distance_m, payload.is_dev_simulated)
        ev_type = "geo_checkpoint"
        ev_ref = f"within_{radius}m:{'dev_sim' if payload.is_dev_simulated else 'browser_gps'}"
        feedback = (
            f"Proximity verified ({distance_m:.0f}m from target)."
            + (" [Flagged for review: rapid location jump detected]" if vel_flags else "")
        )

    # ---------- 2. MULTIPLE-CHOICE QUESTION ----------
    elif vtype == "mcq":
        if not payload.answer:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please select an answer.")
        if sha256_text(normalize_answer(payload.answer)) != cfg.get("correct_hash"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not quite right — check the clue and try again.")
        ev_type = "mcq"
        ev_ref = normalize_answer(payload.answer)
        ev_hash = sha256_text(ev_ref)
        feedback = "Correct answer verified!"

    # ---------- 3. TEXT ANSWER ----------
    elif vtype == "text_answer":
        if not payload.answer:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter your clue answer.")
        norm = normalize_answer(payload.answer)
        ans_hash = sha256_text(norm)
        accepted = cfg.get("accepted_hashes", [])
        if ans_hash not in accepted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="That clue answer didn't match. Review the landmark hint and retry.")
        ev_type = "text"
        ev_ref = norm
        ev_hash = ans_hash
        feedback = "Cipher answer verified!"

    # ---------- 4. QR CODE CHECKPOINT (WITH REPLAY PREVENTION) ----------
    elif vtype == "qr":
        if not payload.qr_code:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter or scan a QR checkpoint code.")
        norm_qr = normalize_answer(payload.qr_code)
        qr_hash = sha256_text(norm_qr)
        if qr_hash != cfg.get("qr_hash"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid QR checkpoint code.")

        # Replay check: block same user reusing the same QR across attempts
        replay = (
            db.query(Evidence)
            .filter(
                Evidence.evidence_type == "qr",
                Evidence.sha256_hash == qr_hash,
                Evidence.user_id == user.id,
            )
            .first()
        )
        if replay:
            append_risk_flag(attempt, "qr_replay_attempt", user, delta_score=10.0)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="QR replay detected: this checkpoint was already redeemed by your account.")

        ev_type = "qr"
        ev_ref = "qr_verified_hash"
        ev_hash = qr_hash
        feedback = "QR checkpoint validated!"

    # ---------- 5. IMAGE EVIDENCE (DUPLICATE SHA-256 CHECK + HUMAN MODERATION) ----------
    elif vtype == "image_evidence":
        if not payload.image_data_url or not payload.image_data_url.startswith(ALLOWED_IMAGE_PREFIXES):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Upload a valid JPEG, PNG, or WebP image evidence file.",
            )
        try:
            raw_b64 = payload.image_data_url.split(",", 1)[1]
            decoded = base64.b64decode(raw_b64, validate=True)
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Corrupted image data.") from exc

        if len(decoded) > 1_000_000:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image exceeds 1 MB limit.")

        ev_hash = sha256_text(raw_b64)
        dup = (
            db.query(Evidence)
            .filter(Evidence.evidence_type == "image", Evidence.sha256_hash == ev_hash)
            .first()
        )
        if dup:
            append_risk_flag(attempt, "duplicate_image_evidence", user, delta_score=20.0)
            stage_risk_flags.append("duplicate_image_evidence")

        sub_status = "pending_review"
        ev_type = "image"
        ev_ref = f"inline_dev_image:{len(decoded)}bytes"
        feedback = (
            "Photo evidence submitted for human moderation review before XP payout."
            + (" [Flagged: duplicate image hash detected]" if dup else "")
        )

    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported verification type: {vtype}")

    # Persist submission + evidence
    if existing_sub:
        existing_sub.status = sub_status
        existing_sub.distance_m = distance_m
        existing_sub.feedback = feedback
        existing_sub.risk_flags = stage_risk_flags
    else:
        db.add(
            StageSubmission(
                attempt_id=attempt.id,
                stage_id=stage.id,
                user_id=user.id,
                status=sub_status,
                distance_m=distance_m,
                feedback=feedback,
                risk_flags=stage_risk_flags,
            )
        )

    db.add(
        Evidence(
            attempt_id=attempt.id,
            stage_id=stage.id,
            user_id=user.id,
            evidence_type=ev_type,
            payload_ref=ev_ref,
            caption=payload.caption,
            sha256_hash=ev_hash,
            review_status="pending_review" if sub_status == "pending_review" else "verified",
        )
    )
    db.flush()

    final = finalize_mission_if_ready(db, user, mission, attempt)
    db.commit()

    return {
        "stage_id": stage.id,
        "stage_status": sub_status,
        "feedback": feedback,
        "distance_m": distance_m,
        "stage_risk_flags": stage_risk_flags,
        **final,
    }
