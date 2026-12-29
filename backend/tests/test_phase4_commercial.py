"""Comprehensive Phase 4 Commercial tests: agency isolation, campaign lifecycle, admin approval gate, sandbox payment + GST invoice + commission, tracking, and CSV export."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["EARTHBOUND_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_phase4.db"
os.environ["RATE_LIMIT_AUTH_PER_MINUTE"] = "200"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.core.security import auth_rate_limiter
from app.db.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    db_file = Path("test_phase4.db")
    if db_file.exists():
        db_file.unlink()
    auth_rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    if db_file.exists():
        db_file.unlink()


def _reg(client: TestClient, email: str, username: str) -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "BizPassword!2026", "username": username, "privacy_consent": True},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_phase4_commercial_agency_isolation_and_billing(client: TestClient):
    ag1_h = _reg(client, "agency1@example.com", "agency_one")
    ag2_h = _reg(client, "agency2@example.com", "agency_two")
    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@earthbound.dev", "password": "EarthboundDev!2026"},
    ).json()["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    # 1. Both apply as agencies -> admin approves both -> auto-creates isolated Agency rows
    a1 = client.post(
        "/api/v1/business/applications",
        headers=ag1_h,
        json={
            "company_name": "Orbit Media Pvt Ltd",
            "brand_name": "Orbit Media",
            "business_category": "Advertising / Media Agency",
            "contact_email": "ops@orbitmedia.example",
            "city_name": "Mumbai",
            "is_agency_applicant": True,
            "package_slug": "city-explorer",
        },
    ).json()
    client.patch(f"/api/v1/control/advertisers/{a1['id']}/status?new_status=approved", headers=admin_h)

    a2 = client.post(
        "/api/v1/business/applications",
        headers=ag2_h,
        json={
            "company_name": "Apex Ad Group",
            "brand_name": "Apex Ads",
            "business_category": "Advertising / Media Agency",
            "contact_email": "ops@apexads.example",
            "city_name": "Mumbai",
            "is_agency_applicant": True,
            "package_slug": "discovery-starter",
        },
    ).json()
    client.patch(f"/api/v1/control/advertisers/{a2['id']}/status?new_status=approved", headers=admin_h)

    # 2. Agency 1 adds a client brand
    cl1 = client.post(
        "/api/v1/business/agency/clients",
        headers=ag1_h,
        json={
            "brand_name": "Coastal Footwear",
            "company_name": "Coastal Gear Ltd",
            "contact_email": "brand@coastal.example",
            "city_name": "Mumbai",
        },
    )
    assert cl1.status_code == 201
    cl1_id = cl1.json()["id"]

    # Agency 2 CANNOT attach Agency 1's client brand -> 403!
    steal = client.post(
        "/api/v1/business/campaigns",
        headers=ag2_h,
        json={
            "name": "Unauthorized Campaign",
            "brand_name": "Coastal Footwear",
            "objective": "Test cross-agency block",
            "agency_client_id": cl1_id,
            "budget_inr": 5000,
            "terms_accepted": True,
        },
    )
    assert steal.status_code == 403

    # 3. Agency 1 creates a legitimate campaign draft -> submit -> CANNOT pay before approval!
    camp = client.post(
        "/api/v1/business/campaigns",
        headers=ag1_h,
        json={
            "name": "Marine Drive Stride Hunt",
            "brand_name": "Coastal Footwear",
            "campaign_type": "sponsored_mission",
            "objective": "Drive safe walking exploration along Marine Drive promenade.",
            "target_city": "Mumbai",
            "target_zone": "Marine Drive",
            "agency_client_id": cl1_id,
            "budget_inr": 10000,
            "terms_accepted": True,
        },
    )
    assert camp.status_code == 201
    c_id = camp.json()["id"]
    assert camp.json()["status"] == "draft"

    pay_early = client.post(f"/api/v1/business/campaigns/{c_id}/pay-sandbox", headers=ag1_h)
    assert pay_early.status_code == 400

    # Submit for review
    sub = client.post(f"/api/v1/business/campaigns/{c_id}/submit", headers=ag1_h)
    assert sub.status_code == 200 and sub.json()["status"] == "pending_review"

    # Agency 2 CANNOT access Agency 1's campaign CSV -> 403!
    forbidden_csv = client.get(f"/api/v1/business/campaigns/{c_id}/report.csv", headers=ag2_h)
    assert forbidden_csv.status_code == 403

    # 4. Admin approves campaign -> approved_awaiting_payment
    rev = client.patch(
        f"/api/v1/control/campaigns/{c_id}/review?decision=approved_awaiting_payment&notes=Safe+public+zone",
        headers=admin_h,
    )
    assert rev.status_code == 200 and rev.json()["status"] == "approved_awaiting_payment"

    # 5. Sandbox payment activates campaign & creates GST invoice + 15% agency commission
    paid = client.post(f"/api/v1/business/campaigns/{c_id}/pay-sandbox", headers=ag1_h)
    assert paid.status_code == 200
    assert paid.json()["campaign"]["status"] == "active"
    inv = paid.json()["invoice"]
    assert inv["subtotal_inr"] == 10000
    assert inv["tax_gst_inr"] == 1800
    assert inv["total_inr"] == 11800
    assert inv["commission_inr"] == 1500
    assert inv["is_sandbox"] is True

    # 6. Track measured & verified events -> verify CSV export
    client.post(f"/api/v1/business/campaigns/{c_id}/track", headers=ag1_h, json={"event_type": "impression"})
    client.post(f"/api/v1/business/campaigns/{c_id}/track", headers=ag1_h, json={"event_type": "start"})
    client.post(f"/api/v1/business/campaigns/{c_id}/track", headers=ag1_h, json={"event_type": "verified_completion"})

    csv_resp = client.get(f"/api/v1/business/campaigns/{c_id}/report.csv", headers=ag1_h)
    assert csv_resp.status_code == 200
    assert "Verified Completions,1,verified" in csv_resp.text

    # 7. Admin overview distinguishes live_revenue_inr (0) vs sandbox_paid_inr (11800)
    ov = client.get("/api/v1/control/overview", headers=admin_h).json()
    assert ov["metrics"]["live_revenue_inr"] == 0
    assert ov["metrics"]["sandbox_paid_inr"] == 11800
    assert ov["metrics"]["active_campaigns"] == 1
