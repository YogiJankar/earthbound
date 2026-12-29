"""Phase 3 Multiplayer router: Teams, Invites, Treasures & Inventory, Leaderboards, and Events."""

from __future__ import annotations

import math
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user, get_optional_user
from app.db.database import get_db
from app.db.models import (
    AuditLog,
    Event,
    EventParticipant,
    PlayerStatistics,
    Team,
    TeamInvite,
    TeamMembership,
    Treasure,
    TreasureDiscovery,
    User,
    UserBlock,
    UserProfile,
    XpTransaction,
)
from app.services.game_engine import (
    award_xp,
    haversine_meters,
    normalize_answer,
    sha256_text,
    unlock_achievement,
)
from app.services.notifications import push_notification

router = APIRouter(tags=["multiplayer"])


# ---------------- Schemas ----------------
class CreateTeamRequest(BaseModel):
    name: str = Field(min_length=3, max_length=60)
    description: Optional[str] = Field(default=None, max_length=280)
    city_name: str = Field(default="Mumbai", max_length=100)
    is_public: bool = True


class JoinTeamByCodeRequest(BaseModel):
    invite_code: str = Field(min_length=4, max_length=16)


class InvitePlayerRequest(BaseModel):
    username: str = Field(min_length=2, max_length=64)


class RespondInviteRequest(BaseModel):
    accept: bool


class DiscoverTreasureRequest(BaseModel):
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)
    qr_code: Optional[str] = Field(default=None, max_length=120)
    is_dev_simulated: bool = False


def _gen_invite_code() -> str:
    return f"EB-{secrets.token_hex(2).upper()}"


def _blocked_user_ids(db: Session, user_id: str) -> set[str]:
    out_blocks = db.query(UserBlock).filter(UserBlock.blocker_user_id == user_id).all()
    in_blocks = db.query(UserBlock).filter(UserBlock.blocked_user_id == user_id).all()
    return {b.blocked_user_id for b in out_blocks} | {b.blocker_user_id for b in in_blocks}


def _team_summary(db: Session, team: Team, current_user_id: str | None) -> dict:
    memberships = db.query(TeamMembership).filter(TeamMembership.team_id == team.id).all()
    total_xp = 0
    total_completed = 0
    member_list = []
    is_member = False
    for mem in memberships:
        if current_user_id and mem.user_id == current_user_id:
            is_member = True
        u = db.query(User).filter(User.id == mem.user_id, User.deleted_at.is_(None)).first()
        if not u:
            continue
        total_xp += u.stats.total_xp
        total_completed += u.stats.missions_completed
        member_list.append(
            {
                "username": u.profile.username,
                "avatar_key": u.profile.avatar_key,
                "team_role": mem.team_role,
                "level": u.stats.level,
                "total_xp": u.stats.total_xp,
            }
        )
    return {
        "id": team.id,
        "name": team.name,
        "description": team.description,
        "city_name": team.city_name,
        "is_public": team.is_public,
        "invite_code": team.invite_code if is_member else None,
        "member_count": len(member_list),
        "total_xp": total_xp,
        "missions_completed": total_completed,
        "is_member": is_member,
        "members": member_list if is_member else [],
    }


# ---------------- TEAMS ----------------
@router.get("/teams")
def list_teams(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    my_memberships = db.query(TeamMembership).filter(TeamMembership.user_id == user.id).all()
    my_team_ids = {m.team_id for m in my_memberships}

    teams = db.query(Team).order_by(Team.created_at.desc()).all()
    out = []
    for t in teams:
        if t.is_public or t.id in my_team_ids:
            out.append(_team_summary(db, t, user.id))

    pending_invites = (
        db.query(TeamInvite)
        .filter(TeamInvite.invitee_user_id == user.id, TeamInvite.status == "pending")
        .all()
    )
    invites_out = []
    for inv in pending_invites:
        t = db.query(Team).filter(Team.id == inv.team_id).first()
        inviter = db.query(UserProfile).filter(UserProfile.user_id == inv.inviter_user_id).first()
        if t:
            invites_out.append(
                {
                    "id": inv.id,
                    "team_id": t.id,
                    "team_name": t.name,
                    "inviter_username": inviter.username if inviter else "Explorer",
                    "created_at": inv.created_at,
                }
            )
    return {"teams": out, "pending_invites": invites_out}


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_team(
    payload: CreateTeamRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    name = payload.name.strip()
    if db.query(Team).filter(Team.name.ilike(name)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A team with this name already exists.")

    code = _gen_invite_code()
    while db.query(Team).filter(Team.invite_code == code).first():
        code = _gen_invite_code()

    team = Team(
        name=name,
        description=payload.description.strip() if payload.description else None,
        city_name=payload.city_name.strip() or "Mumbai",
        owner_user_id=user.id,
        invite_code=code,
        is_public=payload.is_public,
    )
    db.add(team)
    db.flush()
    db.add(TeamMembership(team_id=team.id, user_id=user.id, team_role="owner"))
    db.add(AuditLog(actor_user_id=user.id, action="team.created", resource_type="team", resource_id=team.id))
    db.commit()
    return _team_summary(db, team, user.id)


@router.post("/teams/{team_id}/join")
def join_public_team(team_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found.")
    if not team.is_public:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This team is invite-only. Use an invite code.")
    existing = db.query(TeamMembership).filter(TeamMembership.team_id == team.id, TeamMembership.user_id == user.id).first()
    if not existing:
        db.add(TeamMembership(team_id=team.id, user_id=user.id, team_role="member"))
        push_notification(db, team.owner_user_id, "team_invite", "New team member", f"{user.profile.username} joined {team.name}.")
        db.commit()
    return _team_summary(db, team, user.id)


@router.post("/teams/join-by-code")
def join_by_code(
    payload: JoinTeamByCodeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.query(Team).filter(Team.invite_code == payload.invite_code.strip().upper()).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid team invite code.")
    existing = db.query(TeamMembership).filter(TeamMembership.team_id == team.id, TeamMembership.user_id == user.id).first()
    if not existing:
        db.add(TeamMembership(team_id=team.id, user_id=user.id, team_role="member"))
        db.commit()
    return _team_summary(db, team, user.id)


@router.post("/teams/{team_id}/leave")
def leave_team(team_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mem = db.query(TeamMembership).filter(TeamMembership.team_id == team_id, TeamMembership.user_id == user.id).first()
    if not mem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="You are not a member of this team.")
    db.delete(mem)
    db.commit()
    return {"message": "Left team."}


@router.post("/teams/{team_id}/invite", status_code=status.HTTP_201_CREATED)
def invite_player(
    team_id: str,
    payload: InvitePlayerRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found.")
    mem = db.query(TeamMembership).filter(TeamMembership.team_id == team.id, TeamMembership.user_id == user.id).first()
    if not mem:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team members can invite players.")

    target_prof = db.query(UserProfile).filter(UserProfile.username == payload.username.strip()).first()
    if not target_prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Explorer username not found.")
    if target_prof.user_id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot invite yourself.")
    if target_prof.user_id in _blocked_user_ids(db, user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot invite this player.")

    already_member = (
        db.query(TeamMembership)
        .filter(TeamMembership.team_id == team.id, TeamMembership.user_id == target_prof.user_id)
        .first()
    )
    if already_member:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Player is already in this team.")

    inv = TeamInvite(team_id=team.id, inviter_user_id=user.id, invitee_user_id=target_prof.user_id, status="pending")
    db.add(inv)
    push_notification(
        db,
        target_prof.user_id,
        "team_invite",
        f"Team Invite: {team.name}",
        f"{user.profile.username} invited you to join {team.name}.",
    )
    db.commit()
    return {"id": inv.id, "status": inv.status}


@router.post("/teams/invites/{invite_id}/respond")
def respond_invite(
    invite_id: str,
    payload: RespondInviteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = db.query(TeamInvite).filter(TeamInvite.id == invite_id, TeamInvite.invitee_user_id == user.id).first()
    if not inv or inv.status != "pending":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pending invite not found.")
    inv.status = "accepted" if payload.accept else "declined"
    if payload.accept:
        exists = db.query(TeamMembership).filter(TeamMembership.team_id == inv.team_id, TeamMembership.user_id == user.id).first()
        if not exists:
            db.add(TeamMembership(team_id=inv.team_id, user_id=user.id, team_role="member"))
    db.commit()
    return {"id": inv.id, "status": inv.status}


# ---------------- TREASURES & COLLECTIBLES ----------------
@router.get("/treasures")
def list_treasures_with_inventory(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    settings = get_settings()
    discovered_map = {
        d.treasure_id: d.discovered_at
        for d in db.query(TreasureDiscovery).filter(TreasureDiscovery.user_id == user.id).all()
    }
    treasures = db.query(Treasure).all()
    return {
        "discovered_count": len(discovered_map),
        "total_count": len(treasures),
        "dev_simulation_enabled": settings.is_dev,
        "treasures": [
            {
                "id": t.id,
                "title": t.title,
                "clue_text": t.clue_text,
                "rarity": t.rarity,
                "xp_reward": t.xp_reward,
                "zone_name": t.location.zone_name if t.location else "Mumbai",
                "location_name": t.location.name if t.location else "Mumbai",
                "lat": t.location.lat if t.location else None,
                "lng": t.location.lng if t.location else None,
                "proximity_radius_m": t.location.proximity_radius_m if t.location else 180,
                "requires_qr": bool(t.qr_token_hash),
                "dev_qr_demo": t.dev_qr_demo if settings.is_dev else None,
                "discovered": t.id in discovered_map,
                "discovered_at": discovered_map.get(t.id),
                "data_origin": t.data_origin,
            }
            for t in treasures
        ],
    }


@router.post("/treasures/{treasure_id}/discover")
def discover_treasure(
    treasure_id: str,
    payload: DiscoverTreasureRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    treasure = db.query(Treasure).filter(Treasure.id == treasure_id).first()
    if not treasure:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treasure not found.")
    if treasure.location and treasure.location.is_exclusion_zone:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Safety block: restricted location.")

    existing = (
        db.query(TreasureDiscovery)
        .filter(TreasureDiscovery.treasure_id == treasure.id, TreasureDiscovery.user_id == user.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Collectible already in your inventory.")

    if payload.is_dev_simulated and not settings.is_dev:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Simulated discovery disabled in production.")

    if treasure.location:
        if payload.lat is None or payload.lng is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Proximity check coordinates required.")
        dist = haversine_meters(payload.lat, payload.lng, treasure.location.lat, treasure.location.lng)
        if dist > treasure.location.proximity_radius_m:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"You are {math.ceil(dist)}m away from the digital collectible drop zone (radius {treasure.location.proximity_radius_m}m).",
            )

    if treasure.qr_token_hash:
        if not payload.qr_code:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="QR validation code required for this collectible.")
        if sha256_text(normalize_answer(payload.qr_code)) != treasure.qr_token_hash:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid collectible QR code.")

    db.add(TreasureDiscovery(treasure_id=treasure.id, user_id=user.id))
    user.stats.discoveries_count = (user.stats.discoveries_count or 0) + 1
    award_xp(db, user, treasure.xp_reward, f"Treasure discovered: {treasure.title}", "treasure", treasure.id)
    push_notification(
        db,
        user.id,
        "treasure",
        f"Collectible Unlocked: {treasure.title}",
        f"{treasure.rarity.upper()} relic added to your inventory (+{treasure.xp_reward} XP).",
    )
    db.flush()
    ach = unlock_achievement(db, user, "relic-seeker")
    unlocked = [ach] if ach else []
    if ach:
        push_notification(db, user.id, "achievement", f"Achievement: {ach['title']}", f"Earned +{ach['xp_bonus']} bonus XP!")
    db.add(AuditLog(actor_user_id=user.id, action="treasure.discovered", resource_type="treasure", resource_id=treasure.id))
    db.commit()
    return {
        "message": f"Discovered {treasure.title}! (+{treasure.xp_reward} XP)",
        "xp_awarded": treasure.xp_reward,
        "unlocked_achievements": unlocked,
    }


# ---------------- LEADERBOARDS (100% Live DB) ----------------
@router.get("/leaderboards")
def get_leaderboard(
    scope: str = Query(default="global", pattern="^(global|city|nearby|weekly|monthly|team)$"),
    city: Optional[str] = Query(default=None),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    blocked = _blocked_user_ids(db, user.id) if user else set()

    if scope == "team":
        teams = db.query(Team).filter(Team.is_public.is_(True)).all()
        rows = [_team_summary(db, t, user.id if user else None) for t in teams]
        rows.sort(key=lambda x: x["total_xp"], reverse=True)
        return {
            "scope": "team",
            "entries": [
                {
                    "rank": idx + 1,
                    "name": r["name"],
                    "city_name": r["city_name"],
                    "score_xp": r["total_xp"],
                    "member_count": r["member_count"],
                    "missions_completed": r["missions_completed"],
                }
                for idx, r in enumerate(rows[:25])
            ],
        }

    # Weekly / Monthly sum from real append-only xp_transactions
    if scope in {"weekly", "monthly"}:
        days = 7 if scope == "weekly" else 30
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        txs = db.query(XpTransaction).filter(XpTransaction.created_at >= cutoff).all()
        totals: dict[str, int] = {}
        for tx in txs:
            totals[tx.user_id] = totals.get(tx.user_id, 0) + tx.amount
        entries = []
        for uid, score in sorted(totals.items(), key=lambda kv: kv[1], reverse=True):
            if uid in blocked:
                continue
            u = db.query(User).filter(User.id == uid, User.deleted_at.is_(None)).first()
            if not u or u.profile.profile_visibility == "private":
                continue
            entries.append(
                {
                    "user_id": u.id,
                    "username": u.profile.username,
                    "avatar_key": u.profile.avatar_key,
                    "city_name": u.profile.city_name,
                    "level": u.stats.level,
                    "score_xp": score,
                    "missions_completed": u.stats.missions_completed,
                }
            )
        return {
            "scope": scope,
            "entries": [{"rank": i + 1, **e} for i, e in enumerate(entries[:25])],
        }

    # Global / City / Nearby (privacy-safe opt-in only)
    users = db.query(User).filter(User.deleted_at.is_(None), User.is_active.is_(True)).all()
    filtered = []
    for u in users:
        if u.id in blocked:
            continue
        if u.profile.profile_visibility == "private" and (not user or u.id != user.id):
            continue
        if scope == "city":
            target_city = (city or (user.profile.city_name if user else "Mumbai")).strip().lower()
            if u.profile.city_name.strip().lower() != target_city:
                continue
        if scope == "nearby":
            if not u.profile.location_sharing_opt_in:
                continue
        filtered.append(u)

    filtered.sort(key=lambda x: (x.stats.total_xp, x.stats.missions_completed), reverse=True)
    return {
        "scope": scope,
        "privacy_note": "Private profiles and blocked accounts are excluded. Nearby only includes players who explicitly opted in to ~400m approximate location.",
        "entries": [
            {
                "rank": i + 1,
                "user_id": u.id,
                "username": u.profile.username,
                "avatar_key": u.profile.avatar_key,
                "city_name": u.profile.city_name,
                "level": u.stats.level,
                "score_xp": u.stats.total_xp,
                "missions_completed": u.stats.missions_completed,
                "is_me": bool(user and u.id == user.id),
            }
            for i, u in enumerate(filtered[:25])
        ],
    }


# ---------------- EVENTS ----------------
@router.get("/events")
def list_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    joined_ids = {
        ep.event_id for ep in db.query(EventParticipant).filter(EventParticipant.user_id == user.id).all()
    }
    events = db.query(Event).order_by(Event.starts_at.asc()).all()
    out = []
    for ev in events:
        count = db.query(EventParticipant).filter(EventParticipant.event_id == ev.id).count()
        out.append(
            {
                "id": ev.id,
                "title": ev.title,
                "description": ev.description,
                "city_name": ev.city_name,
                "event_type": ev.event_type,
                "starts_at": ev.starts_at,
                "ends_at": ev.ends_at,
                "status": ev.status,
                "is_sponsored": ev.is_sponsored,
                "participant_count": count,
                "joined": ev.id in joined_ids,
                "data_origin": ev.data_origin,
            }
        )
    return out


@router.post("/events/{event_id}/toggle-join")
def toggle_join_event(event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    existing = (
        db.query(EventParticipant)
        .filter(EventParticipant.event_id == ev.id, EventParticipant.user_id == user.id)
        .first()
    )
    if existing:
        db.delete(existing)
        joined = False
    else:
        db.add(EventParticipant(event_id=ev.id, user_id=user.id))
        push_notification(db, user.id, "event", f"Event RSVP: {ev.title}", f"You're registered for {ev.title}.")
        joined = True
    db.commit()
    count = db.query(EventParticipant).filter(EventParticipant.event_id == ev.id).count()
    return {"event_id": ev.id, "joined": joined, "participant_count": count}
