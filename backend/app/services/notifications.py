"""Notification helper honoring player preferences."""

from sqlalchemy.orm import Session

from app.db.models import Notification, UserPreference

PREF_MAP = {
    "team_invite": "notify_team_invites",
    "treasure": "notify_treasure_drops",
    "event": "notify_events",
    "mission": "notify_mission_reminders",
}


def push_notification(
    db: Session,
    user_id: str,
    category: str,
    title: str,
    body: str,
) -> Notification | None:
    pref_field = PREF_MAP.get(category)
    if pref_field:
        prefs = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
        if prefs and not getattr(prefs, pref_field, True):
            return None

    note = Notification(user_id=user_id, category=category, title=title, body=body)
    db.add(note)
    return note
