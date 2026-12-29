"""EARTHBOUND Control (Admin) router: RBAC-protected platform overview, evidence/reports moderation, advertiser & campaign approvals, and revenue telemetry."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import ADMIN_ROLES, require_roles
from app.db.database import get_db
from app.db.models import (
    AdvertiserApplication,
    Agency,
    AuditLog,
    Campaign,
    City,
    CommercialPackage,
    Evidence,
    Location,
    Mission,
    MissionAttempt,
    Payment,
    Report,
    StageSubmission,
    User,
)
from app.services.game_engine import finalize_mission_if_ready
from app.services.notifications import push_notification

router = APIRouter(prefix="/control", tags=["control"])


@router.get("/overview")
def control_overview(
    _admin: User = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    total_players = db.query(User).filter(User.role == "player", User.deleted_at.is_(None)).count()
    verified_players = (
        db.query(User)
        .filter(User.role == "player", User.email_verified.is_(True), User.deleted_at.is_(None))
        .count()
    )
    total_cities = db.query(City).count()
    candidate_locations = db.query(Location).filter(Location.is_exclusion_zone.is_(False)).count()
    exclusion_zones = db.query(Location).filter(Location.is_exclusion_zone.is_(True)).count()
    total_missions = db.query(Mission).count()
    total_attempts = db.query(MissionAttempt).count()
    pending_advertisers = (
        db.query(AdvertiserApplication)
        .filter(AdvertiserApplication.status == "pending_review")
        .count()
    )
    approved_advertisers = (
        db.query(AdvertiserApplication)
        .filter(AdvertiserApplication.status == "approved")
        .count()
    )
    pending_campaigns = db.query(Campaign).filter(Campaign.status == "pending_review").count()
    active_campaigns = db.query(Campaign).filter(Campaign.status == "active").count()

    paid_payments = db.query(Payment).filter(Payment.status == "paid").all()
    sandbox_paid_inr = sum(p.amount_inr for p in paid_payments if p.is_sandbox)
    live_revenue_inr = sum(p.amount_inr for p in paid_payments if not p.is_sandbox)

    pending_evidence = db.query(Evidence).filter(Evidence.review_status == "pending_review").count()
    flagged_attempts = [
        a
        for a in db.query(MissionAttempt).order_by(MissionAttempt.accepted_at.desc()).limit(50).all()
        if a.risk_flags
    ][:10]

    recent_audit = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(10).all()
    applications = (
        db.query(AdvertiserApplication)
        .order_by(AdvertiserApplication.created_at.desc())
        .limit(20)
        .all()
    )

    return {
        "metrics": {
            "total_players": total_players,
            "verified_players": verified_players,
            "total_cities": total_cities,
            "candidate_locations": candidate_locations,
            "exclusion_zones": exclusion_zones,
            "total_missions": total_missions,
            "mission_attempts": total_attempts,
            "pending_advertiser_applications": pending_advertisers,
            "approved_advertisers": approved_advertisers,
            "pending_campaigns": pending_campaigns,
            "active_campaigns": active_campaigns,
            "pending_evidence_reviews": pending_evidence,
            "flagged_attempts_count": len(flagged_attempts),
            "live_revenue_inr": live_revenue_inr,
            "sandbox_paid_inr": sandbox_paid_inr,
            "revenue_note": (
                f"Live: ₹{live_revenue_inr:,} · Sandbox Test: ₹{sandbox_paid_inr:,} "
                "(No real cards charged until live payment gateway keys are configured)."
            ),
        },
        "data_integrity_note": "All counts reflect live rows in the active database. Sandbox payments are tracked separately from real revenue.",
        "advertiser_applications": [
            {
                "id": a.id,
                "company_name": a.company_name,
                "brand_name": a.brand_name,
                "business_category": a.business_category,
                "contact_email": a.contact_email,
                "city_name": a.city_name,
                "is_agency_applicant": a.is_agency_applicant,
                "package_slug": a.package_slug,
                "status": a.status,
                "created_at": a.created_at,
            }
            for a in applications
        ],
        "flagged_attempts": [
            {
                "attempt_id": fa.id,
                "mission_id": fa.mission_id,
                "user_id": fa.user_id,
                "status": fa.status,
                "risk_flags": fa.risk_flags,
            }
            for fa in flagged_attempts
        ],
        "recent_audit_logs": [
            {
                "id": log.id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "created_at": log.created_at,
            }
            for log in recent_audit
        ],
    }


@router.get("/evidence")
def list_evidence_queue(
    _admin: User = Depends(require_roles({"super_admin", "platform_admin", "content_moderator", "mission_manager"})),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Evidence)
        .filter(Evidence.evidence_type == "image")
        .order_by(Evidence.created_at.desc())
        .limit(30)
        .all()
    )
    out = []
    for ev in rows:
        attempt = db.query(MissionAttempt).filter(MissionAttempt.id == ev.attempt_id).first()
        mission = db.query(Mission).filter(Mission.id == attempt.mission_id).first() if attempt else None
        out.append(
            {
                "id": ev.id,
                "attempt_id": ev.attempt_id,
                "mission_title": mission.title if mission else "Mission",
                "user_id": ev.user_id,
                "evidence_type": ev.evidence_type,
                "caption": ev.caption,
                "sha256_hash": ev.sha256_hash,
                "review_status": ev.review_status,
                "risk_flags": attempt.risk_flags if attempt else [],
                "created_at": ev.created_at,
            }
        )
    return out


@router.patch("/evidence/{evidence_id}/review")
def review_evidence(
    evidence_id: str,
    decision: str,
    notes: str = "",
    admin: User = Depends(require_roles({"super_admin", "platform_admin", "content_moderator", "mission_manager"})),
    db: Session = Depends(get_db),
):
    if decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Decision must be 'approved' or 'rejected'.")
    ev = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found.")

    ev.review_status = decision
    ev.reviewed_by = admin.id
    ev.review_notes = notes or None

    sub = (
        db.query(StageSubmission)
        .filter(StageSubmission.attempt_id == ev.attempt_id, StageSubmission.stage_id == ev.stage_id)
        .first()
    )
    if sub:
        sub.status = "verified" if decision == "approved" else "rejected"
        sub.feedback = f"Moderator {decision}: {notes}" if notes else f"Moderator {decision}."

    attempt = db.query(MissionAttempt).filter(MissionAttempt.id == ev.attempt_id).first()
    final = None
    if attempt:
        mission = db.query(Mission).filter(Mission.id == attempt.mission_id).first()
        player = db.query(User).filter(User.id == attempt.user_id).first()
        if mission and player:
            db.flush()
            final = finalize_mission_if_ready(db, player, mission, attempt)

    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action=f"evidence.{decision}",
            resource_type="evidence",
            resource_id=ev.id,
        )
    )
    db.commit()
    return {"id": ev.id, "review_status": ev.review_status, "mission_outcome": final}


@router.get("/reports")
def list_reports(
    _admin: User = Depends(require_roles({"super_admin", "platform_admin", "content_moderator", "customer_support"})),
    db: Session = Depends(get_db),
):
    rows = db.query(Report).order_by(Report.created_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "target_type": r.target_type,
            "target_id": r.target_id,
            "reason": r.reason,
            "details": r.details,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.patch("/reports/{report_id}/review")
def review_report(
    report_id: str,
    decision: str,
    admin: User = Depends(require_roles({"super_admin", "platform_admin", "content_moderator"})),
    db: Session = Depends(get_db),
):
    if decision not in {"actioned", "dismissed"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Decision must be 'actioned' or 'dismissed'.")
    rep = db.query(Report).filter(Report.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    rep.status = decision
    rep.reviewed_by = admin.id
    db.add(AuditLog(actor_user_id=admin.id, action=f"report.{decision}", resource_type="report", resource_id=rep.id))
    db.commit()
    return {"id": rep.id, "status": rep.status}


@router.get("/campaigns")
def list_all_campaigns(
    _admin: User = Depends(require_roles({"super_admin", "platform_admin", "advertiser_manager", "finance_manager"})),
    db: Session = Depends(get_db),
):
    rows = db.query(Campaign).order_by(Campaign.created_at.desc()).limit(40).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "brand_name": c.brand_name,
            "campaign_type": c.campaign_type,
            "target_city": c.target_city,
            "target_zone": c.target_zone,
            "budget_inr": c.budget_inr,
            "spend_inr": c.spend_inr,
            "status": c.status,
            "commission_rate_pct": c.commission_rate_pct,
            "created_at": c.created_at,
        }
        for c in rows
    ]


@router.patch("/campaigns/{campaign_id}/review")
def review_campaign(
    campaign_id: str,
    decision: str,
    notes: str = "",
    admin: User = Depends(require_roles({"super_admin", "platform_admin", "advertiser_manager"})),
    db: Session = Depends(get_db),
):
    if decision not in {"approved_awaiting_payment", "rejected", "paused", "closed"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid campaign decision.")
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    c.status = decision
    if notes:
        c.admin_notes = notes
    push_notification(
        db,
        c.owner_user_id,
        "event",
        f"Campaign Review: {c.name}",
        f"Status updated to {decision.replace('_', ' ')}." + (f" Note: {notes}" if notes else ""),
    )
    db.add(AuditLog(actor_user_id=admin.id, action=f"campaign.{decision}", resource_type="campaign", resource_id=c.id))
    db.commit()
    return {"id": c.id, "status": c.status}


@router.patch("/packages/{slug}")
def update_package_price(
    slug: str,
    starting_price_inr: int,
    _admin: User = Depends(require_roles({"super_admin", "platform_admin", "finance_manager"})),
    db: Session = Depends(get_db),
):
    if starting_price_inr < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Price cannot be negative.")
    pkg = db.query(CommercialPackage).filter(CommercialPackage.slug == slug).first()
    if not pkg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Package not found.")
    pkg.starting_price_inr = starting_price_inr
    db.commit()
    return {"slug": pkg.slug, "starting_price_inr": pkg.starting_price_inr}


@router.patch("/advertisers/{application_id}/status")
def update_advertiser_status(
    application_id: str,
    new_status: str,
    admin: User = Depends(require_roles({"super_admin", "platform_admin", "advertiser_manager"})),
    db: Session = Depends(get_db),
):
    if new_status not in {"approved", "rejected", "pending_review", "paused"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status.")
    row = db.query(AdvertiserApplication).filter(AdvertiserApplication.id == application_id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Advertiser application not found.")
    row.status = new_status

    # Auto-provision Agency workspace & promote non-admin applicant role upon approval
    if new_status == "approved":
        owner = db.query(User).filter(User.id == row.owner_user_id).first()
        if owner and owner.role not in ADMIN_ROLES:
            owner.role = "agency" if row.is_agency_applicant else "advertiser"
        if row.is_agency_applicant:
            existing_agency = db.query(Agency).filter(Agency.owner_user_id == row.owner_user_id).first()
            if not existing_agency:
                db.add(
                    Agency(
                        owner_user_id=row.owner_user_id,
                        legal_name=row.company_name,
                        contact_email=row.contact_email,
                        commission_rate_pct=15.0,
                        status="active",
                    )
                )

    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action=f"advertiser.{new_status}",
            resource_type="advertiser",
            resource_id=row.id,
        )
    )
    db.commit()
    return {"id": row.id, "status": row.status}
