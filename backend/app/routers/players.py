"""Player profile, preferences, and real DB-backed dashboard router."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.security import approximate_coord, get_current_user
from app.db.database import get_db
from app.db.models import (
    Achievement,
    Mission,
    MissionAttempt,
    PlayerStatistics,
    Treasure,
    User,
    UserAchievement,
    UserProfile,
    XpTransaction,
)
from app.schemas.api import (
    PreferencesOut,
    ProfileOut,
    UpdatePreferencesRequest,
    UpdateProfileRequest,
)

router = APIRouter(prefix="/players", tags=["players"])


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user)):
    return user.profile


@router.patch("/profile", response_model=ProfileOut)
def update_profile(
    payload: UpdateProfileRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = user.profile
    if payload.username is not None and payload.username != profile.username:
        exists = db.query(UserProfile).filter(UserProfile.username == payload.username, UserProfile.user_id != user.id).first()
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This username is already taken.")
        profile.username = payload.username
    if payload.display_name is not None:
        profile.display_name = payload.display_name
    if payload.avatar_key is not None:
        profile.avatar_key = payload.avatar_key
    if payload.preferred_language is not None:
        profile.preferred_language = payload.preferred_language
    if payload.city_name is not None:
        profile.city_name = payload.city_name
    if payload.interests is not None:
        profile.interests = payload.interests
    if payload.profile_visibility is not None:
        profile.profile_visibility = payload.profile_visibility
    if payload.location_sharing_opt_in is not None:
        profile.location_sharing_opt_in = payload.location_sharing_opt_in
        if not payload.location_sharing_opt_in:
            profile.approx_lat = None
            profile.approx_lng = None

    # Only store privacy-rounded approximate coordinates if the player explicitly opted in
    if profile.location_sharing_opt_in and payload.approx_lat is not None and payload.approx_lng is not None:
        profile.approx_lat = approximate_coord(payload.approx_lat)
        profile.approx_lng = approximate_coord(payload.approx_lng)

    db.commit()
    db.refresh(profile)
    return profile


@router.patch("/preferences", response_model=PreferencesOut)
def update_preferences(
    payload: UpdatePreferencesRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = user.preferences
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(prefs, field, value)
    db.commit()
    db.refresh(prefs)
    return prefs


@router.get("/dashboard")
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stats = user.stats
    xp_in_level = stats.total_xp % 500
    xp_for_next_level = 500

    # Real leaderboard rank computed from DB player_statistics (excluding zero-ambiguity issues)
    higher_count = db.query(PlayerStatistics).filter(PlayerStatistics.total_xp > stats.total_xp).count()
    total_players = db.query(User).filter(User.role == "player", User.deleted_at.is_(None)).count()
    rank = higher_count + 1 if total_players > 0 else 1

    # Daily & nearby missions from DB (pilot seed clearly tagged)
    daily_mission = db.query(Mission).filter(Mission.is_daily.is_(True)).first()
    sponsored_mission = db.query(Mission).filter(Mission.is_sponsored.is_(True)).first()
    accepted_attempts = db.query(MissionAttempt).filter(MissionAttempt.user_id == user.id).all()
    attempt_map = {a.mission_id: a.status for a in accepted_attempts}

    nearby_missions = (
        db.query(Mission)
        .order_by(desc(Mission.is_daily), Mission.reward_xp)
        .limit(4)
        .all()
    )

    treasures = db.query(Treasure).limit(4).all()
    unlocked_ids = {
        ua.achievement_id
        for ua in db.query(UserAchievement).filter(UserAchievement.user_id == user.id).all()
    }
    achievements = db.query(Achievement).all()

    return {
        "player": {
            "username": user.profile.username,
            "avatar_key": user.profile.avatar_key,
            "city_name": user.profile.city_name,
            "email_verified": user.email_verified,
            "level": stats.level,
            "total_xp": stats.total_xp,
            "xp_in_level": xp_in_level,
            "xp_for_next_level": xp_for_next_level,
            "missions_completed": stats.missions_completed,
            "missions_accepted": len(accepted_attempts),
            "discoveries_count": stats.discoveries_count,
            "cities_explored": stats.cities_explored,
            "current_streak_days": stats.current_streak_days,
            "leaderboard_rank": rank,
            "total_registered_players": total_players,
        },
        "daily_mission": _mission_card(daily_mission, attempt_map) if daily_mission else None,
        "sponsored_opportunity": _mission_card(sponsored_mission, attempt_map) if sponsored_mission else None,
        "nearby_missions": [_mission_card(m, attempt_map) for m in nearby_missions],
        "treasures": [
            {
                "id": t.id,
                "title": t.title,
                "clue_text": t.clue_text,
                "rarity": t.rarity,
                "xp_reward": t.xp_reward,
                "zone_name": t.location.zone_name if t.location else "Mumbai",
                "status": t.status,
                "data_origin": t.data_origin,
            }
            for t in treasures
        ],
        "achievements": [
            {
                "id": a.id,
                "slug": a.slug,
                "title": a.title,
                "description": a.description,
                "category": a.category,
                "icon_key": a.icon_key,
                "xp_bonus": a.xp_bonus,
                "unlocked": a.id in unlocked_ids,
            }
            for a in achievements
        ],
        "phase_notices": {
            "events": "Live multiplayer events activate in Phase 3.",
            "teams": "Team creation & invitations activate in Phase 3.",
            "discoveries": "Verified GPS + clue completion awards XP in Phase 2.",
        },
    }


def _mission_card(m: Mission, attempt_map: dict[str, str]) -> dict:
    return {
        "id": m.id,
        "title": m.title,
        "description": m.description,
        "category": m.category,
        "difficulty": m.difficulty,
        "estimated_minutes": m.estimated_minutes,
        "reward_xp": m.reward_xp,
        "zone_name": m.location.zone_name if m.location else "Mumbai",
        "status": m.status,
        "is_sponsored": m.is_sponsored,
        "sponsor_name": m.sponsor_name,
        "is_daily": m.is_daily,
        "data_origin": m.data_origin,
        "attempt_status": attempt_map.get(m.id),
    }


@router.get("/xp-ledger")
def get_xp_ledger(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(XpTransaction)
        .filter(XpTransaction.user_id == user.id)
        .order_by(XpTransaction.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "total_xp": user.stats.total_xp,
        "level": user.stats.level,
        "transactions": [
            {
                "id": r.id,
                "amount": r.amount,
                "reason": r.reason,
                "reference_type": r.reference_type,
                "reference_id": r.reference_id,
                "created_at": r.created_at,
            }
            for r in rows
        ],
    }
