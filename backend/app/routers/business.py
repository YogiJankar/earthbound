"""EARTHBOUND Business router (Phase 4): packages, onboarding, isolated agency clients, campaigns, sandbox billing, invoices, and CSV reports."""

from __future__ import annotations

import csv
import io
import secrets
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import ADMIN_ROLES, get_current_user
from app.db.database import get_db
from app.services.payment_provider import (
    create_razorpay_order,
    is_razorpay_configured,
    verify_razorpay_signature,
    verify_razorpay_webhook_signature,
)
from app.db.models import (
    AdvertiserApplication,
    Agency,
    AgencyClient,
    AuditLog,
    Campaign,
    CampaignMetricEvent,
    CommercialPackage,
    Invoice,
    Payment,
    User,
)
from app.schemas.api import (
    AdvertiserApplicationCreate,
    AdvertiserApplicationOut,
    CommercialPackageOut,
)

router = APIRouter(prefix="/business", tags=["business"])

GST_RATE = 0.18


class AgencyClientCreate(BaseModel):
    brand_name: str = Field(min_length=2, max_length=140)
    company_name: str = Field(min_length=2, max_length=160)
    contact_email: EmailStr
    city_name: str = Field(default="Mumbai", max_length=100)


class CampaignCreate(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    brand_name: str = Field(min_length=2, max_length=140)
    campaign_type: str = Field(
        default="sponsored_mission",
        pattern="^(sponsored_mission|branded_treasure_hunt|city_exploration|brand_awareness|event_campaign|tourism_campaign)$",
    )
    objective: str = Field(min_length=5, max_length=1000)
    target_city: str = Field(default="Mumbai", max_length=100)
    target_zone: str = Field(default="Marine Drive", max_length=100)
    cta_label: Optional[str] = Field(default="Learn More", max_length=60)
    landing_url: Optional[str] = Field(default=None, max_length=255)
    reward_xp: int = Field(default=200, ge=50, le=1000)
    audience_suitability: str = Field(default="all_ages", pattern="^(all_ages|teens_plus|adults)$")
    duration_days: int = Field(default=14, ge=1, le=365)
    budget_inr: int = Field(default=2999, ge=500, le=50_000_000)
    agency_client_id: Optional[str] = None
    terms_accepted: bool = False
    submit_for_review: bool = False


class TrackEventRequest(BaseModel):
    event_type: str = Field(pattern="^(impression|view|start|verified_completion|qr_scan)$")
    zone_name: str = Field(default="Mumbai", max_length=100)


def _campaign_metrics(db: Session, campaign: Campaign) -> dict:
    events = db.query(CampaignMetricEvent).filter(CampaignMetricEvent.campaign_id == campaign.id).all()
    impressions = sum(1 for e in events if e.event_type == "impression")
    views = sum(1 for e in events if e.event_type == "view")
    starts = sum(1 for e in events if e.event_type == "start")
    verified_completions = sum(1 for e in events if e.event_type == "verified_completion")
    qr_scans = sum(1 for e in events if e.event_type == "qr_scan")
    completion_rate = round((verified_completions / starts) * 100, 1) if starts > 0 else 0.0
    cpvc = round(campaign.spend_inr / verified_completions, 2) if verified_completions > 0 else None
    return {
        "impressions_measured": impressions,
        "views_measured": views,
        "starts_measured": starts,
        "verified_completions": verified_completions,
        "qr_scans_verified": qr_scans,
        "completion_rate_pct": completion_rate,
        "cost_per_verified_completion_inr": cpvc,
        "budget_utilisation_pct": round((campaign.spend_inr / campaign.budget_inr) * 100, 1) if campaign.budget_inr > 0 else 0.0,
    }


def _serialize_campaign(db: Session, c: Campaign) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "brand_name": c.brand_name,
        "campaign_type": c.campaign_type,
        "objective": c.objective,
        "target_city": c.target_city,
        "target_zone": c.target_zone,
        "cta_label": c.cta_label,
        "landing_url": c.landing_url,
        "reward_xp": c.reward_xp,
        "audience_suitability": c.audience_suitability,
        "duration_days": c.duration_days,
        "budget_inr": c.budget_inr,
        "spend_inr": c.spend_inr,
        "commission_rate_pct": c.commission_rate_pct,
        "agency_id": c.agency_id,
        "agency_client_id": c.agency_client_id,
        "status": c.status,
        "admin_notes": c.admin_notes,
        "created_at": c.created_at,
        "metrics": _campaign_metrics(db, c),
    }


def _assert_campaign_access(user: User, campaign: Campaign) -> None:
    if user.role in ADMIN_ROLES:
        return
    if campaign.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to access this campaign.")


# ---------------- PACKAGES & ONBOARDING ----------------
@router.get("/packages", response_model=List[CommercialPackageOut])
def list_packages(db: Session = Depends(get_db)):
    return db.query(CommercialPackage).all()


@router.get("/applications/mine", response_model=List[AdvertiserApplicationOut])
def list_my_applications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(AdvertiserApplication)
        .filter(AdvertiserApplication.owner_user_id == user.id)
        .order_by(AdvertiserApplication.created_at.desc())
        .all()
    )


@router.post("/applications", response_model=AdvertiserApplicationOut, status_code=status.HTTP_201_CREATED)
def submit_application(
    payload: AdvertiserApplicationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = AdvertiserApplication(
        owner_user_id=user.id,
        company_name=payload.company_name.strip(),
        brand_name=payload.brand_name.strip(),
        business_category=payload.business_category.strip(),
        contact_email=payload.contact_email.strip().lower(),
        city_name=payload.city_name.strip(),
        website_url=payload.website_url.strip() if payload.website_url else None,
        is_agency_applicant=payload.is_agency_applicant,
        package_slug=payload.package_slug,
        status="pending_review",
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(app_row)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="advertiser.application_submitted",
            resource_type="advertiser",
            resource_id=app_row.id,
            metadata_json={"is_agency": payload.is_agency_applicant, "city": payload.city_name},
        )
    )
    db.commit()
    db.refresh(app_row)
    return app_row


# ---------------- AGENCY MULTI-CLIENT ISOLATION ----------------
@router.get("/agency")
def get_my_agency(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    agency = db.query(Agency).filter(Agency.owner_user_id == user.id).first()
    if not agency:
        return {"agency": None, "clients": []}
    clients = (
        db.query(AgencyClient)
        .filter(AgencyClient.agency_id == agency.id)
        .order_by(AgencyClient.created_at.desc())
        .all()
    )
    return {
        "agency": {
            "id": agency.id,
            "legal_name": agency.legal_name,
            "contact_email": agency.contact_email,
            "commission_rate_pct": agency.commission_rate_pct,
            "status": agency.status,
        },
        "clients": [
            {
                "id": cl.id,
                "brand_name": cl.brand_name,
                "company_name": cl.company_name,
                "contact_email": cl.contact_email,
                "city_name": cl.city_name,
                "created_at": cl.created_at,
            }
            for cl in clients
        ],
    }


@router.post("/agency/clients", status_code=status.HTTP_201_CREATED)
def create_agency_client(
    payload: AgencyClientCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    agency = db.query(Agency).filter(Agency.owner_user_id == user.id).first()
    if not agency:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approved agency account required before adding client brands.",
        )
    client = AgencyClient(
        agency_id=agency.id,
        brand_name=payload.brand_name.strip(),
        company_name=payload.company_name.strip(),
        contact_email=payload.contact_email.strip().lower(),
        city_name=payload.city_name.strip(),
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return {
        "id": client.id,
        "agency_id": client.agency_id,
        "brand_name": client.brand_name,
        "company_name": client.company_name,
        "contact_email": client.contact_email,
        "city_name": client.city_name,
    }


# ---------------- CAMPAIGNS ----------------
@router.get("/campaigns")
def list_my_campaigns(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Campaign)
        .filter(Campaign.owner_user_id == user.id)
        .order_by(Campaign.created_at.desc())
        .all()
    )
    return [_serialize_campaign(db, c) for c in rows]


@router.post("/campaigns", status_code=status.HTTP_201_CREATED)
def create_campaign(
    payload: CampaignCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.terms_accepted:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please accept campaign safety and disclosure terms.")

    agency = db.query(Agency).filter(Agency.owner_user_id == user.id).first()
    agency_client_id = None
    commission_pct = 0.0
    if payload.agency_client_id:
        if not agency:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only approved agencies can attach client brands.")
        cl = (
            db.query(AgencyClient)
            .filter(AgencyClient.id == payload.agency_client_id, AgencyClient.agency_id == agency.id)
            .first()
        )
        if not cl:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Client brand does not belong to your agency.")
        agency_client_id = cl.id
        commission_pct = agency.commission_rate_pct
    elif agency:
        commission_pct = agency.commission_rate_pct

    approved_app = (
        db.query(AdvertiserApplication)
        .filter(AdvertiserApplication.owner_user_id == user.id, AdvertiserApplication.status == "approved")
        .first()
    )

    c = Campaign(
        owner_user_id=user.id,
        advertiser_id=approved_app.id if approved_app else None,
        agency_id=agency.id if agency else None,
        agency_client_id=agency_client_id,
        name=payload.name.strip(),
        brand_name=payload.brand_name.strip(),
        campaign_type=payload.campaign_type,
        objective=payload.objective.strip(),
        target_city=payload.target_city.strip(),
        target_zone=payload.target_zone.strip(),
        cta_label=payload.cta_label,
        landing_url=payload.landing_url,
        reward_xp=payload.reward_xp,
        audience_suitability=payload.audience_suitability,
        duration_days=payload.duration_days,
        budget_inr=payload.budget_inr,
        commission_rate_pct=commission_pct,
        status="pending_review" if payload.submit_for_review else "draft",
        terms_accepted=True,
    )
    db.add(c)
    db.flush()
    db.add(AuditLog(actor_user_id=user.id, action="campaign.created", resource_type="campaign", resource_id=c.id))
    db.commit()
    db.refresh(c)
    return _serialize_campaign(db, c)


@router.post("/campaigns/{campaign_id}/submit")
def submit_campaign_for_review(campaign_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    _assert_campaign_access(user, c)
    if c.status not in {"draft", "rejected"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot submit campaign in '{c.status}' state.")
    c.status = "pending_review"
    db.add(AuditLog(actor_user_id=user.id, action="campaign.submitted", resource_type="campaign", resource_id=c.id))
    db.commit()
    return _serialize_campaign(db, c)


@router.post("/campaigns/{campaign_id}/pay-sandbox")
def pay_campaign_sandbox(campaign_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Sandbox checkout: activates an approved campaign without charging real cards."""
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    _assert_campaign_access(user, c)

    if c.status != "approved_awaiting_payment":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Campaign must be approved by an administrator before payment can activate it.",
        )

    subtotal = c.budget_inr
    gst = round(subtotal * GST_RATE)
    total = subtotal + gst
    commission = round(subtotal * (c.commission_rate_pct / 100.0))

    payment = Payment(
        campaign_id=c.id,
        owner_user_id=user.id,
        provider="sandbox",
        provider_ref=f"SBX-{secrets.token_hex(4).upper()}",
        amount_inr=total,
        is_sandbox=True,
        status="paid",
    )
    db.add(payment)
    db.flush()

    inv_num = f"EB-INV-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}"
    invoice = Invoice(
        campaign_id=c.id,
        payment_id=payment.id,
        owner_user_id=user.id,
        invoice_number=inv_num,
        subtotal_inr=subtotal,
        tax_gst_inr=gst,
        commission_inr=commission,
        total_inr=total,
        is_sandbox=True,
        status="paid",
    )
    db.add(invoice)

    c.status = "active"
    c.spend_inr = subtotal
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="campaign.paid_sandbox_activated",
            resource_type="campaign",
            resource_id=c.id,
            metadata_json={"invoice_number": inv_num, "total_inr": total, "sandbox": True},
        )
    )
    db.commit()
    return {
        "message": "SANDBOX PAYMENT CONFIRMED (No real card charged). Campaign is now active!",
        "campaign": _serialize_campaign(db, c),
        "invoice": {
            "invoice_number": inv_num,
            "subtotal_inr": subtotal,
            "tax_gst_inr": gst,
            "commission_inr": commission,
            "total_inr": total,
            "is_sandbox": True,
        },
    }


@router.post("/campaigns/{campaign_id}/track")
def track_campaign_event(
    campaign_id: str,
    payload: TrackEventRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    _assert_campaign_access(user, c)
    kind = "verified" if payload.event_type in {"verified_completion", "qr_scan"} else "measured"
    db.add(
        CampaignMetricEvent(
            campaign_id=c.id,
            event_type=payload.event_type,
            metric_kind=kind,
            zone_name=payload.zone_name,
        )
    )
    db.commit()
    return {"recorded": payload.event_type, "metric_kind": kind, "metrics": _campaign_metrics(db, c)}


@router.get("/campaigns/{campaign_id}/report.csv")
def export_campaign_csv(campaign_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    _assert_campaign_access(user, c)
    m = _campaign_metrics(db, c)

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Metric", "Value", "Classification"])
    w.writerow(["Campaign Name", c.name, "metadata"])
    w.writerow(["Brand", c.brand_name, "metadata"])
    w.writerow(["Status", c.status, "metadata"])
    w.writerow(["Budget (INR)", c.budget_inr, "billing"])
    w.writerow(["Spend (INR)", c.spend_inr, "sandbox_billing"])
    w.writerow(["Impressions", m["impressions_measured"], "measured"])
    w.writerow(["Mission Views", m["views_measured"], "measured"])
    w.writerow(["Mission Starts", m["starts_measured"], "measured"])
    w.writerow(["Verified Completions", m["verified_completions"], "verified"])
    w.writerow(["QR Scans", m["qr_scans_verified"], "verified"])
    w.writerow(["Completion Rate (%)", m["completion_rate_pct"], "derived"])
    w.writerow(["Cost per Verified Completion (INR)", m["cost_per_verified_completion_inr"] or "N/A", "derived"])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="earthbound-campaign-{c.id[:8]}.csv"'},
    )


@router.get("/invoices")
def list_my_invoices(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Invoice)
        .filter(Invoice.owner_user_id == user.id)
        .order_by(Invoice.issued_at.desc())
        .all()
    )
    out = []
    for inv in rows:
        camp = db.query(Campaign).filter(Campaign.id == inv.campaign_id).first()
        out.append(
            {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "campaign_name": camp.name if camp else "Campaign",
                "subtotal_inr": inv.subtotal_inr,
                "tax_gst_inr": inv.tax_gst_inr,
                "commission_inr": inv.commission_inr,
                "total_inr": inv.total_inr,
                "is_sandbox": inv.is_sandbox,
                "status": inv.status,
                "issued_at": inv.issued_at,
            }
        )
    return out


# ---------------- OPTIONAL RAZORPAY INTEGRATION BOUNDARY ----------------
class RazorpayVerifyRequest(BaseModel):
    razorpay_order_id: str = Field(min_length=4, max_length=120)
    razorpay_payment_id: str = Field(min_length=4, max_length=120)
    razorpay_signature: str = Field(min_length=16, max_length=256)


@router.get("/integrations/status")
def payment_integration_status():
    settings = get_settings()
    configured = is_razorpay_configured(
        settings.payment_provider,
        settings.payment_key_id,
        settings.payment_key_secret,
    )
    return {
        "payment_provider": settings.payment_provider,
        "payment_mode": settings.payment_mode,
        "razorpay_configured": configured,
        "sandbox_available": True,
    }


@router.post("/campaigns/{campaign_id}/razorpay/order")
def create_campaign_razorpay_order(
    campaign_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not is_razorpay_configured(settings.payment_provider, settings.payment_key_id, settings.payment_key_secret):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay is not configured on this server (set PAYMENT_PROVIDER=razorpay, PAYMENT_KEY_ID, PAYMENT_KEY_SECRET).",
        )
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    _assert_campaign_access(user, c)
    if c.status != "approved_awaiting_payment":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Campaign must be approved by an administrator before creating a payment order.",
        )

    subtotal = c.budget_inr
    gst = round(subtotal * GST_RATE)
    total = subtotal + gst
    receipt = f"eb-{c.id[:8]}-{secrets.token_hex(3)}"
    is_sandbox = settings.payment_mode.lower() != "live"

    order = create_razorpay_order(
        key_id=settings.payment_key_id,
        key_secret=settings.payment_key_secret,
        amount_inr=total,
        receipt=receipt,
        notes={"campaign_id": c.id, "brand_name": c.brand_name[:40]},
    )

    payment = Payment(
        campaign_id=c.id,
        owner_user_id=user.id,
        provider="razorpay",
        provider_ref=order["order_id"],
        amount_inr=total,
        is_sandbox=is_sandbox,
        status="created",
    )
    db.add(payment)
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="campaign.razorpay_order_created",
            resource_type="campaign",
            resource_id=c.id,
            metadata_json={"order_id": order["order_id"], "total_inr": total, "sandbox": is_sandbox},
        )
    )
    db.commit()

    return {
        "key_id": settings.payment_key_id,
        "order_id": order["order_id"],
        "amount_paise": order["amount_paise"],
        "currency": order["currency"],
        "subtotal_inr": subtotal,
        "tax_gst_inr": gst,
        "total_inr": total,
        "is_sandbox": is_sandbox,
    }


@router.post("/campaigns/{campaign_id}/razorpay/verify")
def verify_campaign_razorpay_payment(
    campaign_id: str,
    payload: RazorpayVerifyRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not is_razorpay_configured(settings.payment_provider, settings.payment_key_id, settings.payment_key_secret):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay is not configured on this server.",
        )

    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    _assert_campaign_access(user, c)

    payment = (
        db.query(Payment)
        .filter(
            Payment.campaign_id == c.id,
            Payment.provider == "razorpay",
            Payment.provider_ref == payload.razorpay_order_id,
        )
        .first()
    )
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matching Razorpay order not found.")
    if payment.status == "paid":
        return {"message": "Payment already verified.", "campaign": _serialize_campaign(db, c)}

    valid = verify_razorpay_signature(
        order_id=payload.razorpay_order_id,
        payment_id=payload.razorpay_payment_id,
        signature=payload.razorpay_signature,
        key_secret=settings.payment_key_secret,
    )
    if not valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Razorpay payment signature.")

    subtotal = c.budget_inr
    gst = round(subtotal * GST_RATE)
    total = subtotal + gst
    commission = round(subtotal * (c.commission_rate_pct / 100.0))

    payment.status = "paid"
    inv_num = f"EB-INV-{datetime.now(timezone.utc).year}-{secrets.token_hex(3).upper()}"
    invoice = Invoice(
        campaign_id=c.id,
        payment_id=payment.id,
        owner_user_id=user.id,
        invoice_number=inv_num,
        subtotal_inr=subtotal,
        tax_gst_inr=gst,
        commission_inr=commission,
        total_inr=total,
        is_sandbox=payment.is_sandbox,
        status="paid",
    )
    db.add(invoice)
    c.status = "active"
    c.spend_inr = subtotal
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="campaign.razorpay_verified_activated",
            resource_type="campaign",
            resource_id=c.id,
            metadata_json={
                "order_id": payload.razorpay_order_id,
                "payment_id": payload.razorpay_payment_id,
                "invoice_number": inv_num,
                "sandbox": payment.is_sandbox,
            },
        )
    )
    db.commit()
    return {
        "message": "Payment verified. Campaign is now active!",
        "campaign": _serialize_campaign(db, c),
        "invoice": {
            "invoice_number": inv_num,
            "subtotal_inr": subtotal,
            "tax_gst_inr": gst,
            "commission_inr": commission,
            "total_inr": total,
            "is_sandbox": payment.is_sandbox,
        },
    }


@router.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.payment_webhook_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay webhook secret is not configured.",
        )
    raw_body = await request.body()
    if not verify_razorpay_webhook_signature(
        raw_body=raw_body,
        signature=x_razorpay_signature or "",
        webhook_secret=settings.payment_webhook_secret,
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook signature.")

    db.add(
        AuditLog(
            actor_user_id=None,
            action="payment.razorpay_webhook_verified",
            resource_type="webhook",
            resource_id="razorpay",
            metadata_json={"bytes": len(raw_body)},
        )
    )
    db.commit()
    return {"received": True}
