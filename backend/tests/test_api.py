"""Comprehensive Phase 1 API tests: auth, RBAC, privacy, missions, business, control, and account deletion."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["EARTHBOUND_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_earthbound.db"
os.environ["RATE_LIMIT_AUTH_PER_MINUTE"] = "100"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.core.security import auth_rate_limiter
from app.db.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    test_db = Path("test_earthbound.db")
    if test_db.exists():
        test_db.unlink()
    auth_rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    if test_db.exists():
        test_db.unlink()


def test_health_endpoint(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["app"] == "EARTHBOUND"
    assert body["database"]["connected"] is True
    assert body["phase"] == "6-release-prep"


def test_world_and_missions_seeded(client: TestClient):
    cities = client.get("/api/v1/world/cities")
    assert cities.status_code == 200
    assert any(c["slug"] == "mumbai" for c in cities.json())

    locs = client.get("/api/v1/world/locations?city_slug=mumbai")
    assert locs.status_code == 200
    assert any(loc["is_exclusion_zone"] for loc in locs.json())
    assert any(not loc["is_exclusion_zone"] for loc in locs.json())

    missions = client.get("/api/v1/missions?lat=18.94&lng=72.82")
    assert missions.status_code == 200
    data = missions.json()
    assert len(data) >= 5
    assert data[0]["distance_km"] is not None
    assert all(m["data_origin"] == "pilot_dev_seed" for m in data)


def test_register_requires_privacy_consent(client: TestClient):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "noconsent@example.com",
            "password": "StrongPassword!123",
            "username": "noconsent_user",
            "privacy_consent": False,
        },
    )
    assert res.status_code == 400


def test_full_player_auth_privacy_and_mission_lifecycle(client: TestClient):
    # 1. Register
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "explorer1@example.com",
            "password": "ExplorerPass!2026",
            "username": "mumbai_scout",
            "avatar_key": "compass",
            "preferred_language": "en",
            "city_name": "Mumbai",
            "interests": ["heritage", "geography"],
            "privacy_consent": True,
        },
    )
    assert reg.status_code == 201, reg.text
    auth_body = reg.json()
    token = auth_body["access_token"]
    verify_tok = auth_body["dev_verification_token"]
    assert auth_body["user"]["role"] == "player"
    assert auth_body["user"]["stats"]["total_xp"] == 0
    assert verify_tok is not None

    headers = {"Authorization": f"Bearer {token}"}

    # 2. Verify email unlocks real First Signal achievement + 50 XP
    ver = client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert ver.status_code == 200
    me = client.get("/api/v1/auth/me", headers=headers).json()
    assert me["email_verified"] is True
    assert me["stats"]["total_xp"] == 50

    # 3. Privacy-rounded approximate location
    patch = client.patch(
        "/api/v1/players/profile",
        headers=headers,
        json={
            "location_sharing_opt_in": True,
            "approx_lat": 18.943812,
            "approx_lng": 72.823544,
        },
    )
    assert patch.status_code == 200
    prof = patch.json()
    # Must NOT store exact raw 6-decimal coordinate
    assert prof["approx_lat"] != 18.943812
    assert prof["approx_lng"] != 72.823544

    # 4. Accept a mission
    missions = client.get("/api/v1/missions", headers=headers).json()
    target_id = missions[0]["id"]
    acc = client.post(f"/api/v1/missions/{target_id}/accept", headers=headers)
    assert acc.status_code == 201
    assert acc.json()["status"] == "accepted"

    # 5. Dashboard reflects live DB state
    dash = client.get("/api/v1/players/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["player"]["missions_accepted"] == 1
    assert dash.json()["player"]["total_xp"] == 125  # 50 (First Signal) + 75 (Zone Scout)

    # 6. Player CANNOT access Control (Admin) endpoint -> 403
    forbidden = client.get("/api/v1/control/overview", headers=headers)
    assert forbidden.status_code == 403

    # 7. Submit Business Advertiser application
    biz = client.post(
        "/api/v1/business/applications",
        headers=headers,
        json={
            "company_name": "Marine Runners Co",
            "brand_name": "Marine Runners",
            "business_category": "Sportswear",
            "contact_email": "partner@marinerunners.example",
            "city_name": "Mumbai",
            "is_agency_applicant": False,
            "package_slug": "discovery-starter",
        },
    )
    assert biz.status_code == 201
    app_id = biz.json()["id"]
    assert biz.json()["status"] == "pending_review"

    # 8. Dev admin CAN access Control overview & approve advertiser application
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@earthbound.dev", "password": "EarthboundDev!2026"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    overview = client.get("/api/v1/control/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["metrics"]["pending_advertiser_applications"] >= 1

    approve = client.patch(
        f"/api/v1/control/advertisers/{app_id}/status?new_status=approved",
        headers=admin_headers,
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    # 9. Forgot & Reset Password flow
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "explorer1@example.com"})
    assert forgot.status_code == 200
    reset_tok = forgot.json()["dev_reset_token"]
    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_tok, "new_password": "NewExplorerPass!2026"},
    )
    assert reset.status_code == 200
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "explorer1@example.com", "password": "NewExplorerPass!2026"},
    )
    assert new_login.status_code == 200

    # 10. Account Deletion
    wrong_confirm = client.request("DELETE", "/api/v1/auth/me", headers=headers, json={"confirm_text": "nope"})
    assert wrong_confirm.status_code == 400
    deleted = client.request("DELETE", "/api/v1/auth/me", headers=headers, json={"confirm_text": "DELETE"})
    assert deleted.status_code == 200
    after_del = client.get("/api/v1/auth/me", headers=headers)
    assert after_del.status_code == 401
