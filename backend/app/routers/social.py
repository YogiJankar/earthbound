"""Social safety & notifications router: notifications inbox, blocking, and reporting."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import AuditLog, Notification, Report, User, UserBlock, UserProfile

router = APIRouter(prefix="/social", tags=["social"])


class BlockUserRequest(BaseModel):
    username: str = Field(min_length=2, max_length=64)


class ReportRequest(BaseModel):
    target_type: str = Field(pattern="^(player|team|mission|treasure)$")
    target_id: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=3, max_length=120)
    details: Optional[str] = Field(default=None, max_length=1000)


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    unread = sum(1 for r in rows if r.read_at is None)
    return {
        "unread_count": unread,
        "notifications": [
            {
                "id": r.id,
                "category": r.category,
                "title": r.title,
                "body": r.body,
                "read_at": r.read_at,
                "created_at": r.created_at,
            }
            for r in rows
        ],
    }


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == user.id)
        .first()
    )
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    note.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": note.id, "read": True}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    rows = db.query(Notification).filter(Notification.user_id == user.id, Notification.read_at.is_(None)).all()
    for r in rows:
        r.read_at = now
    db.commit()
    return {"updated": len(rows)}


@router.get("/blocks")
def list_blocks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(UserBlock).filter(UserBlock.blocker_user_id == user.id).all()
    out = []
    for b in rows:
        prof = db.query(UserProfile).filter(UserProfile.user_id == b.blocked_user_id).first()
        if prof:
            out.append({"user_id": b.blocked_user_id, "username": prof.username, "created_at": b.created_at})
    return out


@router.post("/blocks", status_code=status.HTTP_201_CREATED)
def block_user(payload: BlockUserRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prof = db.query(UserProfile).filter(UserProfile.username == payload.username.strip()).first()
    if not prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Username not found.")
    if prof.user_id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot block yourself.")
    existing = (
        db.query(UserBlock)
        .filter(UserBlock.blocker_user_id == user.id, UserBlock.blocked_user_id == prof.user_id)
        .first()
    )
    if not existing:
        db.add(UserBlock(blocker_user_id=user.id, blocked_user_id=prof.user_id))
        db.commit()
    return {"message": f"Blocked {prof.username}.", "blocked_user_id": prof.user_id}


@router.delete("/blocks/{blocked_user_id}")
def unblock_user(blocked_user_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = (
        db.query(UserBlock)
        .filter(UserBlock.blocker_user_id == user.id, UserBlock.blocked_user_id == blocked_user_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block record not found.")
    db.delete(row)
    db.commit()
    return {"message": "Player unblocked."}


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def submit_report(payload: ReportRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rep = Report(
        reporter_user_id=user.id,
        target_type=payload.target_type,
        target_id=payload.target_id.strip(),
        reason=payload.reason.strip(),
        details=payload.details.strip() if payload.details else None,
        status="pending_review",
    )
    db.add(rep)
    db.flush()
    db.add(AuditLog(actor_user_id=user.id, action="report.submitted", resource_type=payload.target_type, resource_id=rep.id))
    db.commit()
    return {"id": rep.id, "status": rep.status, "message": "Report submitted for moderator review."}
