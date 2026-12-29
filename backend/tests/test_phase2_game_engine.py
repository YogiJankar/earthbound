"""Comprehensive Phase 2 Game Engine tests: stages, GPS proximity, MCQ/text/QR/photo evidence, anti-cheat, moderation, XP ledger, and achievements."""

from __future__ import annotations

import base64
import os
import sys
from pathlib import Path

os.environ["EARTHBOUND_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_phase2.db"
os.environ["RATE_LIMIT_AUTH_PER_MINUTE"] = "200"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.core.security import auth_rate_limiter
from app.db.database import Base, engine
from app.main import app


TINY_PNG_B64 = (
    "data:image/png;base64,"
    + base64.b64encode(
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00"
        b"\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    ).decode()
)


@pytest.fixture(scope="module")
def client():
    db_file = Path("test_phase2.db")
    if db_file.exists():
        db_file.unlink()
    auth_rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    if db_file.exists():
        db_file.unlink()


def _register_player(client: TestClient, email: str, username: str) -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "PlayerPassword!2026",
            "username": username,
            "privacy_consent": True,
        },
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _find_mission(missions: list, title: str) -> dict:
    return next(m for m in missions if m["title"] == title)


def test_templates_available(client: TestClient):
    res = client.get("/api/v1/missions/templates")
    assert res.status_code == 200
    slugs = {t["slug"] for t in res.json()}
    assert {"geo_plus_mcq", "geo_plus_text_clue", "geo_plus_qr", "geo_plus_photo_clue"}.issubset(slugs)


def test_full_phase2_gameplay_anticheat_moderation_and_xp_ledger(client: TestClient):
    headers = _register_player(client, "phase2@example.com", "phase2_runner")
    missions = client.get("/api/v1/missions", headers=headers).json()

    # ---------- 1. Marine Drive (Proximity + MCQ -> instant verify) ----------
    marine = _find_mission(missions, "Arc of the Arabian Sea")
    acc = client.post(f"/api/v1/missions/{marine['id']}/accept", headers=headers)
    assert acc.status_code == 201
    # Zone Scout achievement unlocks on first accepted mission (+75 XP)
    assert any(a["slug"] == "zone-scout" for a in acc.json()["unlocked_achievements"])

    ack = client.post(f"/api/v1/missions/{marine['id']}/acknowledge-safety", headers=headers)
    assert ack.status_code == 200

    stages_data = client.get(f"/api/v1/missions/{marine['id']}/stages", headers=headers).json()
    geo_stage, mcq_stage = stages_data["stages"][0], stages_data["stages"][1]
    target = stages_data["target_location"]

    # Out-of-radius check-in rejected
    far = client.post(
        f"/api/v1/missions/{marine['id']}/stages/{geo_stage['id']}/submit",
        headers=headers,
        json={"lat": target["lat"] + 0.05, "lng": target["lng"], "is_dev_simulated": True},
    )
    assert far.status_code == 400

    # Valid proximity check-in succeeds
    ok_geo = client.post(
        f"/api/v1/missions/{marine['id']}/stages/{geo_stage['id']}/submit",
        headers=headers,
        json={"lat": target["lat"], "lng": target["lng"], "is_dev_simulated": True},
    )
    assert ok_geo.status_code == 200
    assert ok_geo.json()["stage_status"] == "verified"

    # Wrong MCQ rejected
    bad_mcq = client.post(
        f"/api/v1/missions/{marine['id']}/stages/{mcq_stage['id']}/submit",
        headers=headers,
        json={"answer": "East"},
    )
    assert bad_mcq.status_code == 400

    # Correct MCQ completes mission & awards +150 XP
    good_mcq = client.post(
        f"/api/v1/missions/{marine['id']}/stages/{mcq_stage['id']}/submit",
        headers=headers,
        json={"answer": "West"},
    )
    assert good_mcq.status_code == 200
    assert good_mcq.json()["completed"] is True
    assert good_mcq.json()["xp_awarded"] == 150

    # Re-submitting after verified -> 409 farming protection
    dup = client.post(
        f"/api/v1/missions/{marine['id']}/stages/{mcq_stage['id']}/submit",
        headers=headers,
        json={"answer": "West"},
    )
    assert dup.status_code == 409

    # ---------- 2. Fort (Text answer + normalized case) ----------
    fort = _find_mission(missions, "Real-World Detective: Stone & Clocktower")
    client.post(f"/api/v1/missions/{fort['id']}/accept", headers=headers)
    client.post(f"/api/v1/missions/{fort['id']}/acknowledge-safety", headers=headers)
    f_stages = client.get(f"/api/v1/missions/{fort['id']}/stages", headers=headers).json()
    f_target = f_stages["target_location"]
    client.post(
        f"/api/v1/missions/{fort['id']}/stages/{f_stages['stages'][0]['id']}/submit",
        headers=headers,
        json={"lat": f_target["lat"], "lng": f_target["lng"], "is_dev_simulated": True},
    )
    res_txt = client.post(
        f"/api/v1/missions/{fort['id']}/stages/{f_stages['stages'][1]['id']}/submit",
        headers=headers,
        json={"answer": "  art   deco "},
    )
    assert res_txt.status_code == 200
    assert res_txt.json()["completed"] is True

    # ---------- 3. Bandra Sponsored (Impossible Travel Flag + QR + Mumbai Pioneer + Safe Pathfinder) ----------
    bandra = _find_mission(missions, "Coastal Stride Walking Challenge")
    client.post(f"/api/v1/missions/{bandra['id']}/accept", headers=headers)
    ack3 = client.post(f"/api/v1/missions/{bandra['id']}/acknowledge-safety", headers=headers)
    assert any(a["slug"] == "safety-first" for a in ack3.json()["unlocked_achievements"])

    b_stages = client.get(f"/api/v1/missions/{bandra['id']}/stages", headers=headers).json()
    b_target = b_stages["target_location"]
    # Jumping instantly from Fort to Bandra (~12 km in <1s) MUST trigger impossible_travel_speed flag!
    jump = client.post(
        f"/api/v1/missions/{bandra['id']}/stages/{b_stages['stages'][0]['id']}/submit",
        headers=headers,
        json={"lat": b_target["lat"], "lng": b_target["lng"], "is_dev_simulated": True},
    )
    assert jump.status_code == 200
    assert any("impossible_travel_speed" in f for f in jump.json()["stage_risk_flags"])

    # Invalid QR rejected
    bad_qr = client.post(
        f"/api/v1/missions/{bandra['id']}/stages/{b_stages['stages'][1]['id']}/submit",
        headers=headers,
        json={"qr_code": "WRONG-QR"},
    )
    assert bad_qr.status_code == 400

    # Valid QR completes Bandra mission and unlocks Mumbai Pioneer!
    ok_qr = client.post(
        f"/api/v1/missions/{bandra['id']}/stages/{b_stages['stages'][1]['id']}/submit",
        headers=headers,
        json={"qr_code": "eb-bandra-2026"},
    )
    assert ok_qr.status_code == 200
    assert ok_qr.json()["completed"] is True
    assert any(a["slug"] == "mumbai-pioneer" for a in ok_qr.json()["unlocked_achievements"])

    # ---------- 4. Photo Evidence Moderation Queue ----------
    photo_m = _find_mission(missions, "Urban Symmetry Photo Study")
    client.post(f"/api/v1/missions/{photo_m['id']}/accept", headers=headers)
    p_stages = client.get(f"/api/v1/missions/{photo_m['id']}/stages", headers=headers).json()
    p_target = p_stages["target_location"]
    client.post(
        f"/api/v1/missions/{photo_m['id']}/stages/{p_stages['stages'][0]['id']}/submit",
        headers=headers,
        json={"lat": p_target["lat"], "lng": p_target["lng"], "is_dev_simulated": True},
    )
    # Invalid image rejected
    bad_img = client.post(
        f"/api/v1/missions/{photo_m['id']}/stages/{p_stages['stages'][1]['id']}/submit",
        headers=headers,
        json={"image_data_url": "not-an-image"},
    )
    assert bad_img.status_code == 400

    # Valid image goes to pending_review (NOT immediately awarding XP!)
    ok_img = client.post(
        f"/api/v1/missions/{photo_m['id']}/stages/{p_stages['stages'][1]['id']}/submit",
        headers=headers,
        json={"image_data_url": TINY_PNG_B64, "caption": "Symmetric heritage arch"},
    )
    assert ok_img.status_code == 200
    assert ok_img.json()["attempt_status"] == "pending_review"
    assert ok_img.json()["completed"] is False

    # Second upload of identical image hash by another player triggers duplicate_image_evidence risk flag
    headers2 = _register_player(client, "dup@example.com", "dup_checker")
    client.post(f"/api/v1/missions/{photo_m['id']}/accept", headers=headers2)
    dup_img = client.post(
        f"/api/v1/missions/{photo_m['id']}/stages/{p_stages['stages'][1]['id']}/submit",
        headers=headers2,
        json={"image_data_url": TINY_PNG_B64, "caption": "Reused photo"},
    )
    assert dup_img.status_code == 200
    assert "duplicate_image_evidence" in dup_img.json()["stage_risk_flags"]

    # Admin reviews & approves first player's photo -> awards +130 XP!
    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@earthbound.dev", "password": "EarthboundDev!2026"},
    ).json()["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    ov = client.get("/api/v1/control/overview", headers=admin_h).json()
    assert ov["metrics"]["pending_evidence_reviews"] >= 2
    assert ov["metrics"]["flagged_attempts_count"] >= 2

    ev_list = client.get("/api/v1/control/evidence", headers=admin_h).json()
    first_ev = next(e for e in ev_list if e["caption"] == "Symmetric heritage arch")
    review = client.patch(
        f"/api/v1/control/evidence/{first_ev['id']}/review?decision=approved&notes=Safe+public+angle",
        headers=admin_h,
    )
    assert review.status_code == 200
    assert review.json()["mission_outcome"]["completed"] is True
    assert review.json()["mission_outcome"]["xp_awarded"] == 130

    # ---------- 5. Verify Append-Only XP Ledger ----------
    ledger = client.get("/api/v1/players/xp-ledger", headers=headers).json()
    # 75 (Zone Scout) + 150 (Marine) + 280 (Fort) + 100 (Safe Pathfinder) + 200 (Bandra) + 250 (Mumbai Pioneer) + 130 (Photo) = 1185 XP
    assert ledger["total_xp"] == 1185
    assert ledger["level"] == 3  # floor(1185/500) + 1 = 3
    assert len(ledger["transactions"]) == 7
