"""Phase 5 Admin Operations & AI Mission Engine router (RBAC protected)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import ADMIN_ROLES, require_roles
from app.db.database import get_db
from app.db.models import (
    AIGenerationHistory,
    AuditLog,
    City,
    Location,
    Mission,
    MissionAttempt,
    MissionStage,
    PlayerStatistics,
    User,
)
from app.services.ai_mission_engine import generate_mission_draft
from app.services.game_engine import normalize_answer, sha256_text

router = APIRouter(prefix="/control", tags=["control-admin-ai"])

MISSION_ADMIN_ROLES = {"super_admin", "platform_admin", "mission_manager"}


class AIGenerateRequest(BaseModel):
    city_name: str = Field(default="Mumbai", min_length=2, max_length=100)
    zone_name: str = Field(default="Marine Drive", min_length=2, max_length=100)
    location_id: Optional[str] = None
    category: str = Field(default="Discovery", max_length=64)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard|expert)$")
    age_suitability: str = Field(default="all_ages", pattern="^(all_ages|teens_plus|adults)$")
    duration_minutes: int = Field(default=25, ge=5, le=240)
    reward_xp: int = Field(default=200, ge=50, le=500)
    participant_count: int = Field(default=1, ge=1, le=20)
    theme: str = Field(min_length=3, max_length=120)


class CreateCityRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=64, pattern="^[a-z0-9-]+$")
    name: str = Field(min_length=2, max_length=100)
    state_name: Optional[str] = Field(default=None, max_length=100)
    country_code: str = Field(default="IN", min_length=2, max_length=2)
    center_lat: float = Field(ge=-90, le=90)
    center_lng: float = Field(ge=-180, le=180)
    default_zoom: float = Field(default=11.5, ge=5, le=18)
    is_pilot_active: bool = False


class CreateLocationRequest(BaseModel):
    city_slug: str = Field(default="mumbai")
    zone_name: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=3, max_length=140)
    description: Optional[str] = Field(default=None, max_length=500)
    category: str = Field(default="landmark", max_length=64)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    proximity_radius_m: int = Field(default=150, ge=30, le=1000)
    accessibility_notes: Optional[str] = Field(default=None, max_length=300)
    is_exclusion_zone: bool = False


# ---------------- AI MISSION ENGINE ----------------
@router.post("/ai/generate", status_code=status.HTTP_201_CREATED)
def generate_ai_mission(
    payload: AIGenerateRequest,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    location = None
    if payload.location_id:
        location = db.query(Location).filter(Location.id == payload.location_id).first()
    else:
        location = (
            db.query(Location)
            .filter(Location.zone_name.ilike(payload.zone_name), Location.is_exclusion_zone.is_(False))
            .first()
        )

    result = generate_mission_draft(
        db,
        city_name=payload.city_name,
        zone_name=payload.zone_name,
        category=payload.category,
        difficulty=payload.difficulty,
        age_suitability=payload.age_suitability,
        duration_minutes=payload.duration_minutes,
        reward_xp=payload.reward_xp,
        theme=payload.theme,
        participant_count=payload.participant_count,
        location=location,
    )

    draft = AIGenerationHistory(
        requested_by=admin.id,
        provider=result["provider"],
        model=result["model"],
        city_name=payload.city_name,
        zone_name=payload.zone_name,
        prompt_params=payload.model_dump(),
        generated_payload=result["generated_payload"],
        safety_warnings=result["safety_warnings"],
        geo_valid=result["geo_valid"],
        safety_status="pending_review",
        estimated_cost_usd=result["estimated_cost_usd"],
    )
    db.add(draft)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="ai.mission_draft_generated",
            resource_type="ai_draft",
            resource_id=draft.id,
            metadata_json={"provider": draft.provider, "warnings": draft.safety_warnings},
        )
    )
    db.commit()
    db.refresh(draft)
    return {
        "id": draft.id,
        "provider": draft.provider,
        "model": draft.model,
        "city_name": draft.city_name,
        "zone_name": draft.zone_name,
        "safety_status": draft.safety_status,
        "geo_valid": draft.geo_valid,
        "safety_warnings": draft.safety_warnings,
        "estimated_cost_usd": draft.estimated_cost_usd,
        "generated_payload": draft.generated_payload,
        "created_at": draft.created_at,
    }


@router.get("/ai/drafts")
def list_ai_drafts(
    _admin: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    rows = db.query(AIGenerationHistory).order_by(AIGenerationHistory.created_at.desc()).limit(30).all()
    total_cost = round(sum(r.estimated_cost_usd or 0.0 for r in rows), 4)
    return {
        "total_generations": len(rows),
        "total_estimated_cost_usd": total_cost,
        "drafts": [
            {
                "id": r.id,
                "provider": r.provider,
                "model": r.model,
                "city_name": r.city_name,
                "zone_name": r.zone_name,
                "safety_status": r.safety_status,
                "geo_valid": r.geo_valid,
                "safety_warnings": r.safety_warnings,
                "approved_mission_id": r.approved_mission_id,
                "estimated_cost_usd": r.estimated_cost_usd,
                "generated_payload": r.generated_payload,
                "created_at": r.created_at,
            }
            for r in rows
        ],
    }


@router.post("/ai/drafts/{draft_id}/approve")
def approve_ai_draft(
    draft_id: str,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    draft = db.query(AIGenerationHistory).filter(AIGenerationHistory.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI draft not found.")
    if draft.safety_status == "approved":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Draft already approved and published.")

    # Hard safety gate: block unsafe keyword hits or invalid exclusion-zone geometry
    unsafe_hits = [w for w in (draft.safety_warnings or []) if w.startswith("unsafe_keyword:") or "exclusion_zone" in w]
    if not draft.geo_valid or unsafe_hits:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Safety gate blocked publication: {', '.join(unsafe_hits or ['invalid_location'])}",
        )

    params = draft.prompt_params or {}
    payload = draft.generated_payload or {}
    city = db.query(City).filter(City.name.ilike(draft.city_name)).first()
    if not city:
        city = db.query(City).first()
    if not city:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No configured city available.")

    loc = None
    if params.get("location_id"):
        loc = db.query(Location).filter(Location.id == params["location_id"]).first()
    if not loc:
        loc = (
            db.query(Location)
            .filter(Location.zone_name.ilike(draft.zone_name), Location.is_exclusion_zone.is_(False))
            .first()
        )

    mission = Mission(
        city_id=city.id,
        location_id=loc.id if loc else None,
        title=payload.get("title", f"{draft.zone_name} Mission"),
        description=payload.get("description", ""),
        category=params.get("category", "Discovery"),
        difficulty=params.get("difficulty", "medium"),
        estimated_minutes=int(params.get("duration_minutes", 25)),
        reward_xp=int(payload.get("recommended_reward_xp", params.get("reward_xp", 200))),
        verification_method="gps_plus_mcq",
        safety_guidance=payload.get("safety_considerations", "Public pedestrian paths only."),
        instructions=payload.get("instructions", "Complete check-in from a safe public sidewalk."),
        completion_conditions=payload.get("completion_conditions", "Proximity check-in + 1 question."),
        status="approved",
        is_sponsored=False,
        data_origin="ai_human_approved",
    )
    db.add(mission)
    db.flush()

    q = payload.get("question") or {}
    correct = q.get("correct_answer", "Pause on a safe pavement before reading my screen")
    db.add_all(
        [
            MissionStage(
                mission_id=mission.id,
                stage_order=1,
                title=f"{draft.zone_name} Proximity Check-In",
                prompt_text=mission.instructions,
                verification_type="geo_proximity",
                config_json={"min_dwell_seconds": 0},
                requires_manual_review=False,
            ),
            MissionStage(
                mission_id=mission.id,
                stage_order=2,
                title="Safe Exploration Check",
                prompt_text=q.get("prompt", "Confirm safe exploration practice."),
                verification_type="mcq",
                config_json={
                    "options": q.get("options", [correct]),
                    "correct_hash": sha256_text(normalize_answer(correct)),
                    "dev_demo_answer": correct,
                },
                requires_manual_review=False,
            ),
        ]
    )

    draft.safety_status = "approved"
    draft.approved_mission_id = mission.id
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="ai.mission_draft_approved",
            resource_type="mission",
            resource_id=mission.id,
            metadata_json={"draft_id": draft.id},
        )
    )
    db.commit()
    return {"draft_id": draft.id, "safety_status": "approved", "mission_id": mission.id, "mission_title": mission.title}


@router.post("/ai/drafts/{draft_id}/reject")
def reject_ai_draft(
    draft_id: str,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    draft = db.query(AIGenerationHistory).filter(AIGenerationHistory.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI draft not found.")
    draft.safety_status = "rejected"
    db.add(AuditLog(actor_user_id=admin.id, action="ai.mission_draft_rejected", resource_type="ai_draft", resource_id=draft.id))
    db.commit()
    return {"draft_id": draft.id, "safety_status": "rejected"}


# ---------------- MISSION ADMINISTRATION ----------------
@router.get("/missions")
def list_admin_missions(
    _admin: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    rows = db.query(Mission).order_by(Mission.created_at.desc()).all()
    return [
        {
            "id": m.id,
            "title": m.title,
            "category": m.category,
            "difficulty": m.difficulty,
            "reward_xp": m.reward_xp,
            "status": m.status,
            "zone_name": m.location.zone_name if m.location else "Mumbai",
            "data_origin": m.data_origin,
        }
        for m in rows
    ]


@router.patch("/missions/{mission_id}/status")
def update_mission_status(
    mission_id: str,
    new_status: str,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    if new_status not in {"approved", "candidate_review", "paused", "archived"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid mission status.")
    m = db.query(Mission).filter(Mission.id == mission_id).first()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")
    m.status = new_status
    db.add(AuditLog(actor_user_id=admin.id, action=f"mission.status_{new_status}", resource_type="mission", resource_id=m.id))
    db.commit()
    return {"id": m.id, "status": m.status}


@router.post("/missions/{mission_id}/duplicate", status_code=status.HTTP_201_CREATED)
def duplicate_mission(
    mission_id: str,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    src = db.query(Mission).filter(Mission.id == mission_id).first()
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    copy = Mission(
        city_id=src.city_id,
        location_id=src.location_id,
        title=f"{src.title} (Copy)",
        description=src.description,
        category=src.category,
        difficulty=src.difficulty,
        estimated_minutes=src.estimated_minutes,
        reward_xp=src.reward_xp,
        verification_method=src.verification_method,
        safety_guidance=src.safety_guidance,
        instructions=src.instructions,
        completion_conditions=src.completion_conditions,
        status="candidate_review",
        is_sponsored=src.is_sponsored,
        sponsor_name=src.sponsor_name,
        is_daily=False,
        data_origin="admin_duplicated",
    )
    db.add(copy)
    db.flush()

    stages = db.query(MissionStage).filter(MissionStage.mission_id == src.id).order_by(MissionStage.stage_order).all()
    for st in stages:
        db.add(
            MissionStage(
                mission_id=copy.id,
                stage_order=st.stage_order,
                title=st.title,
                prompt_text=st.prompt_text,
                hint_text=st.hint_text,
                verification_type=st.verification_type,
                config_json=dict(st.config_json or {}),
                requires_manual_review=st.requires_manual_review,
            )
        )

    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="mission.duplicated",
            resource_type="mission",
            resource_id=copy.id,
            metadata_json={"source_mission_id": src.id},
        )
    )
    db.commit()
    return {"id": copy.id, "title": copy.title, "status": copy.status, "stages_copied": len(stages)}


# ---------------- CITY & LOCATION GOVERNANCE ----------------
@router.post("/cities", status_code=status.HTTP_201_CREATED)
def create_city(
    payload: CreateCityRequest,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    if db.query(City).filter(City.slug == payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="City slug already exists.")
    c = City(**payload.model_dump())
    db.add(c)
    db.flush()
    db.add(AuditLog(actor_user_id=admin.id, action="city.created", resource_type="city", resource_id=c.id))
    db.commit()
    db.refresh(c)
    return {"id": c.id, "slug": c.slug, "name": c.name, "is_pilot_active": c.is_pilot_active}


@router.get("/locations")
def list_admin_locations(
    _admin: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    rows = db.query(Location).order_by(Location.is_exclusion_zone.desc(), Location.zone_name).all()
    return [
        {
            "id": l.id,
            "zone_name": l.zone_name,
            "name": l.name,
            "category": l.category,
            "lat": l.lat,
            "lng": l.lng,
            "proximity_radius_m": l.proximity_radius_m,
            "safety_status": l.safety_status,
            "is_exclusion_zone": l.is_exclusion_zone,
            "data_origin": l.data_origin,
        }
        for l in rows
    ]


@router.post("/locations", status_code=status.HTTP_201_CREATED)
def create_location(
    payload: CreateLocationRequest,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    city = db.query(City).filter(City.slug == payload.city_slug).first()
    if not city:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="City not found.")
    loc = Location(
        city_id=city.id,
        zone_name=payload.zone_name.strip(),
        name=payload.name.strip(),
        description=payload.description,
        category=payload.category,
        lat=payload.lat,
        lng=payload.lng,
        proximity_radius_m=payload.proximity_radius_m,
        accessibility_notes=payload.accessibility_notes,
        is_exclusion_zone=payload.is_exclusion_zone,
        safety_status="rejected" if payload.is_exclusion_zone else "candidate_review",
        data_origin="admin_created",
    )
    db.add(loc)
    db.flush()
    db.add(AuditLog(actor_user_id=admin.id, action="location.created", resource_type="location", resource_id=loc.id))
    db.commit()
    db.refresh(loc)
    return {
        "id": loc.id,
        "name": loc.name,
        "zone_name": loc.zone_name,
        "safety_status": loc.safety_status,
        "is_exclusion_zone": loc.is_exclusion_zone,
    }


@router.patch("/locations/{location_id}/status")
def update_location_status(
    location_id: str,
    new_status: str,
    admin: User = Depends(require_roles(MISSION_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    if new_status not in {"approved", "candidate_review", "rejected"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid safety status.")
    loc = db.query(Location).filter(Location.id == location_id).first()
    if not loc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found.")
    loc.safety_status = new_status
    db.add(AuditLog(actor_user_id=admin.id, action=f"location.status_{new_status}", resource_type="location", resource_id=loc.id))
    db.commit()
    return {"id": loc.id, "safety_status": loc.safety_status}


# ---------------- OPERATIONAL ANALYTICS & FRAUD RISK ----------------
@router.get("/analytics")
def operational_analytics(
    _admin: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    missions = db.query(Mission).all()
    by_status: dict[str, int] = {}
    for m in missions:
        by_status[m.status] = by_status.get(m.status, 0) + 1

    ai_rows = db.query(AIGenerationHistory).all()
    high_risk_stats = (
        db.query(PlayerStatistics)
        .filter(PlayerStatistics.risk_score > 0)
        .order_by(PlayerStatistics.risk_score.desc())
        .limit(10)
        .all()
    )
    risk_accounts = []
    for st in high_risk_stats:
        u = db.query(User).filter(User.id == st.user_id).first()
        if u:
            risk_accounts.append(
                {
                    "username": u.profile.username,
                    "risk_score": st.risk_score,
                    "missions_completed": st.missions_completed,
                    "note": "Manual review required — never auto-punished on weak signals.",
                }
            )

    return {
        "missions_by_status": by_status,
        "cities_count": db.query(City).count(),
        "ai_usage": {
            "total_drafts": len(ai_rows),
            "approved_drafts": sum(1 for r in ai_rows if r.safety_status == "approved"),
            "rejected_drafts": sum(1 for r in ai_rows if r.safety_status == "rejected"),
            "estimated_total_cost_usd": round(sum(r.estimated_cost_usd or 0.0 for r in ai_rows), 4),
        },
        "risk_accounts": risk_accounts,
        "total_attempts": db.query(MissionAttempt).count(),
    }
