"""Comprehensive Phase 3 Multiplayer tests: teams, invites, treasures, leaderboards, events, notifications, blocks, and reports."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["EARTHBOUND_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_phase3.db"
os.environ["RATE_LIMIT_AUTH_PER_MINUTE"] = "200"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.core.security import auth_rate_limiter
from app.db.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    db_file = Path("test_phase3.db")
    if db_file.exists():
        db_file.unlink()
    auth_rate_limiter.reset()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    if db_file.exists():
        db_file.unlink()


def _reg(client: TestClient, email: str, username: str, city: str = "Mumbai") -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "ExplorerPass!2026",
            "username": username,
            "city_name": city,
            "privacy_consent": True,
        },
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}", "user": r.json()["user"]}


def test_phase3_multiplayer_full_flow(client: TestClient):
    p1 = _reg(client, "captain@example.com", "cap_mumbai", "Mumbai")
    p2 = _reg(client, "scout@example.com", "scout_mumbai", "Mumbai")
    h1 = {"Authorization": p1["Authorization"]}
    h2 = {"Authorization": p2["Authorization"]}

    # ---------- 1. Treasures & Collectibles ----------
    tr_list = client.get("/api/v1/treasures", headers=h1).json()
    assert tr_list["total_count"] >= 4
    tidal = next(t for t in tr_list["treasures"] if t["title"] == "Tidal Compass Shard")

    # Wrong distance rejected
    far = client.post(
        f"/api/v1/treasures/{tidal['id']}/discover",
        headers=h1,
        json={"lat": tidal["lat"] + 0.05, "lng": tidal["lng"], "qr_code": tidal["dev_qr_demo"], "is_dev_simulated": True},
    )
    assert far.status_code == 400

    # Wrong QR rejected
    bad_qr = client.post(
        f"/api/v1/treasures/{tidal['id']}/discover",
        headers=h1,
        json={"lat": tidal["lat"], "lng": tidal["lng"], "qr_code": "WRONG", "is_dev_simulated": True},
    )
    assert bad_qr.status_code == 400

    # Valid discovery awards XP + unlocks Relic Seeker (+150 XP)
    ok_tr = client.post(
        f"/api/v1/treasures/{tidal['id']}/discover",
        headers=h1,
        json={"lat": tidal["lat"], "lng": tidal["lng"], "qr_code": tidal["dev_qr_demo"], "is_dev_simulated": True},
    )
    assert ok_tr.status_code == 200
    assert any(a["slug"] == "relic-seeker" for a in ok_tr.json()["unlocked_achievements"])

    # Duplicate discovery rejected
    dup_tr = client.post(
        f"/api/v1/treasures/{tidal['id']}/discover",
        headers=h1,
        json={"lat": tidal["lat"], "lng": tidal["lng"], "qr_code": tidal["dev_qr_demo"], "is_dev_simulated": True},
    )
    assert dup_tr.status_code == 409

    # ---------- 2. Teams & Invites ----------
    team = client.post(
        "/api/v1/teams",
        headers=h1,
        json={"name": "Marine Nighthawks", "description": "Mumbai explorers", "city_name": "Mumbai", "is_public": True},
    )
    assert team.status_code == 201
    t_id = team.json()["id"]
    inv_code = team.json()["invite_code"]
    assert inv_code.startswith("EB-")

    inv = client.post(f"/api/v1/teams/{t_id}/invite", headers=h1, json={"username": "scout_mumbai"})
    assert inv.status_code == 201

    # Invite notification delivered to p2
    notes = client.get("/api/v1/social/notifications", headers=h2).json()
    assert notes["unread_count"] >= 1
    assert any("Marine Nighthawks" in n["title"] for n in notes["notifications"])

    # Mark all notifications read
    read_all = client.post("/api/v1/social/notifications/read-all", headers=h2)
    assert read_all.status_code == 200
    assert client.get("/api/v1/social/notifications", headers=h2).json()["unread_count"] == 0

    # Accept invite
    teams_p2 = client.get("/api/v1/teams", headers=h2).json()
    assert len(teams_p2["pending_invites"]) == 1
    inv_id = teams_p2["pending_invites"][0]["id"]
    resp = client.post(f"/api/v1/teams/invites/{inv_id}/respond", headers=h2, json={"accept": True})
    assert resp.status_code == 200
    assert resp.json()["status"] == "accepted"

    # Verify combined team XP = p1 (120 + 150 = 270) + p2 (0)
    team_after = client.get("/api/v1/teams", headers=h1).json()["teams"][0]
    assert team_after["member_count"] == 2
    assert team_after["total_xp"] == 270

    # ---------- 3. Leaderboards ----------
    lb_global = client.get("/api/v1/leaderboards?scope=global", headers=h1).json()
    assert lb_global["entries"][0]["username"] == "cap_mumbai"
    assert lb_global["entries"][0]["score_xp"] == 270

    lb_team = client.get("/api/v1/leaderboards?scope=team", headers=h1).json()
    assert lb_team["entries"][0]["name"] == "Marine Nighthawks"

    lb_weekly = client.get("/api/v1/leaderboards?scope=weekly", headers=h1).json()
    assert lb_weekly["entries"][0]["username"] == "cap_mumbai"

    # Nearby only includes opt-in players
    lb_nearby_empty = client.get("/api/v1/leaderboards?scope=nearby", headers=h1).json()
    assert len(lb_nearby_empty["entries"]) == 0
    client.patch("/api/v1/players/profile", headers=h1, json={"location_sharing_opt_in": True, "approx_lat": 18.94, "approx_lng": 72.82})
    lb_nearby = client.get("/api/v1/leaderboards?scope=nearby", headers=h1).json()
    assert len(lb_nearby["entries"]) == 1

    # ---------- 4. Events RSVP ----------
    events = client.get("/api/v1/events", headers=h1).json()
    assert len(events) >= 3
    ev_id = events[0]["id"]
    join_ev = client.post(f"/api/v1/events/{ev_id}/toggle-join", headers=h1).json()
    assert join_ev["joined"] is True and join_ev["participant_count"] == 1
    leave_ev = client.post(f"/api/v1/events/{ev_id}/toggle-join", headers=h1).json()
    assert leave_ev["joined"] is False and leave_ev["participant_count"] == 0

    # ---------- 5. Blocking & Reporting + Admin Review ----------
    blk = client.post("/api/v1/social/blocks", headers=h2, json={"username": "cap_mumbai"})
    assert blk.status_code == 201
    # Blocked player hidden from p2's leaderboard view
    lb_p2 = client.get("/api/v1/leaderboards?scope=global", headers=h2).json()
    assert all(e["username"] != "cap_mumbai" for e in lb_p2["entries"])

    unblk = client.delete(f"/api/v1/social/blocks/{p1['user']['id']}", headers=h2)
    assert unblk.status_code == 200

    rep = client.post(
        "/api/v1/social/reports",
        headers=h2,
        json={"target_type": "mission", "target_id": ev_id, "reason": "Safety check", "details": "Requesting lighting review"},
    )
    assert rep.status_code == 201
    rep_id = rep.json()["id"]

    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@earthbound.dev", "password": "EarthboundDev!2026"},
    ).json()["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_tok}"}

    reps = client.get("/api/v1/control/reports", headers=admin_h).json()
    assert any(r["id"] == rep_id for r in reps)
    rev = client.patch(f"/api/v1/control/reports/{rep_id}/review?decision=actioned", headers=admin_h).json()
    assert rev["status"] == "actioned"
