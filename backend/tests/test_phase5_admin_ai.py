"""Comprehensive Phase 5 Admin & AI Mission Engine tests: safety keyword gate, exclusion-zone block, human approval to playable Mission+Stages, mission pause, city expansion, and operational analytics."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["EARTHBOUND_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_phase5.db"
os.environ["RATE_LIMIT_AUTH_PER_MINUTE"] = "200"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.core.security import auth_rate_limiter
from app.db.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    db_file = Path("test_phase5.db")
    if db_file.exists():
        db_file.unlink()
    auth_rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    if db_file.exists():
        db_file.unlink()


def test_phase5_admin_ai_safety_gates_and_governance(client: TestClient):
    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@earthbound.dev", "password": "EarthboundDev!2026"},
    ).json()["access_token"]
    h = {"Authorization": f"Bearer {admin_tok}"}

    # Regular player cannot call AI generator -> 403
    p = client.post(
        "/api/v1/auth/register",
        json={"email": "p5@example.com", "password": "PlayerPass!2026", "username": "p5_player", "privacy_consent": True},
    )
    ph = {"Authorization": f"Bearer {p.json()['access_token']}"}
    assert client.post("/api/v1/control/ai/generate", headers=ph, json={"theme": "Harbour Walk"}).status_code == 403

    # 1. Unsafe AI draft (railway / trespass) -> flagged & BLOCKED from approval!
    unsafe = client.post(
        "/api/v1/control/ai/generate",
        headers=h,
        json={"city_name": "Mumbai", "zone_name": "Marine Drive", "theme": "Climb railway track trespass"},
    )
    assert unsafe.status_code == 201
    u_body = unsafe.json()
    assert u_body["safety_status"] == "pending_review"
    assert any("unsafe_keyword:" in w for w in u_body["safety_warnings"])
    blocked = client.post(f"/api/v1/control/ai/drafts/{u_body['id']}/approve", headers=h)
    assert blocked.status_code == 400

    # 2. Safe AI draft -> pending_review -> human approves -> creates real playable Mission + 2 stages!
    safe = client.post(
        "/api/v1/control/ai/generate",
        headers=h,
        json={
            "city_name": "Mumbai",
            "zone_name": "Bandra",
            "category": "Discovery",
            "difficulty": "easy",
            "theme": "Evening Promenade Heritage",
            "reward_xp": 180,
        },
    )
    assert safe.status_code == 201
    s_body = safe.json()
    assert s_body["provider"] == "rule_based_dev_fallback"
    assert s_body["safety_status"] == "pending_review"
    assert s_body["geo_valid"] is True

    approve = client.post(f"/api/v1/control/ai/drafts/{s_body['id']}/approve", headers=h)
    assert approve.status_code == 200
    new_mission_id = approve.json()["mission_id"]

    # Confirm newly published mission is playable (has 2 stages!)
    client.post(f"/api/v1/missions/{new_mission_id}/accept", headers=ph)
    stages = client.get(f"/api/v1/missions/{new_mission_id}/stages", headers=ph).json()
    assert len(stages["stages"]) == 2

    # Admin can pause mission immediately for safety
    pause = client.patch(f"/api/v1/control/missions/{new_mission_id}/status?new_status=paused", headers=h)
    assert pause.status_code == 200 and pause.json()["status"] == "paused"

    # 3. Multi-city expansion: add Pune without code rewrites + add location
    pune = client.post(
        "/api/v1/control/cities",
        headers=h,
        json={"slug": "pune", "name": "Pune", "state_name": "Maharashtra", "country_code": "IN", "center_lat": 18.5204, "center_lng": 73.8567, "is_pilot_active": False},
    )
    assert pune.status_code == 201
    loc = client.post(
        "/api/v1/control/locations",
        headers=h,
        json={"city_slug": "pune", "zone_name": "Deccan", "name": "JM Road Public Park (Candidate)", "lat": 18.5196, "lng": 73.8415, "is_exclusion_zone": False},
    )
    assert loc.status_code == 201
    app_loc = client.patch(f"/api/v1/control/locations/{loc.json()['id']}/status?new_status=approved", headers=h)
    assert app_loc.status_code == 200 and app_loc.json()["safety_status"] == "approved"

    # 4. Duplicate & Archive mission controls
    dup = client.post(f"/api/v1/control/missions/{new_mission_id}/duplicate", headers=h)
    assert dup.status_code == 201
    assert dup.json()["stages_copied"] == 2
    assert dup.json()["status"] == "candidate_review"
    arch = client.patch(f"/api/v1/control/missions/{dup.json()['id']}/status?new_status=archived", headers=h)
    assert arch.status_code == 200 and arch.json()["status"] == "archived"

    # 5. Operational Analytics
    analytics = client.get("/api/v1/control/analytics", headers=h).json()
    assert analytics["cities_count"] >= 2
    assert analytics["ai_usage"]["total_drafts"] == 2
    assert analytics["ai_usage"]["approved_drafts"] == 1


def test_production_rejects_default_jwt_secret():
    from app.core.config import Settings

    prod_bad = Settings(earthbound_env="production", jwt_secret_key="dev-only-insecure-secret-change-in-production")
    with pytest.raises(RuntimeError):
        prod_bad.validate_runtime_security()

    prod_ok = Settings(earthbound_env="production", jwt_secret_key="x" * 48)
    prod_ok.validate_runtime_security()
