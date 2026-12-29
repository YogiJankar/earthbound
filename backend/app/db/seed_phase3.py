"""Idempotent Phase 3 seed data: Treasure QR hashes & pilot multiplayer events."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.db.models import Event, Treasure
from app.services.game_engine import normalize_answer, sha256_text


def seed_phase3_data(db: Session) -> None:
    # 1. Assign optional QR codes to seeded treasures (for safe digital collectible validation)
    qr_map = {
        "Tidal Compass Shard": "EB-TREASURE-MARINE",
        "Art Deco Meridian Token": "EB-TREASURE-FORT",
        "Highland Basin Relay": "EB-TREASURE-POWAI",
        "Arabian Starlight Relic": "EB-TREASURE-BANDRA",
    }
    for t in db.query(Treasure).all():
        code = qr_map.get(t.title)
        if code and not t.qr_token_hash:
            t.qr_token_hash = sha256_text(normalize_answer(code))
            t.dev_qr_demo = code

    # 2. Seed pilot events (clearly marked pilot_dev_seed)
    if db.query(Event).count() == 0:
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                Event(
                    city_name="Mumbai",
                    title="Mumbai Weekend Promenade Discovery",
                    description="Pilot event preview: team up across Marine Drive, Bandra, and Fort public walkways to collect digital relics safely.",
                    event_type="community_walk",
                    starts_at=now + timedelta(days=2),
                    ends_at=now + timedelta(days=4),
                    status="upcoming",
                    is_sponsored=False,
                    data_origin="pilot_dev_seed",
                ),
                Event(
                    city_name="Mumbai",
                    title="City vs City Preview: Mumbai × Pune",
                    description="Upcoming scheduled inter-city exploration challenge! RSVP now to be notified when City vs City brackets open.",
                    event_type="city_vs_city",
                    starts_at=now + timedelta(days=10),
                    ends_at=now + timedelta(days=17),
                    status="upcoming",
                    is_sponsored=False,
                    data_origin="pilot_dev_seed",
                ),
                Event(
                    city_name="Mumbai",
                    title="Arabian Starlight Digital Treasure Drop",
                    description="Time-limited digital collectible drop along approved Bandra public promenade. No digging or trespassing permitted.",
                    event_type="treasure_drop",
                    starts_at=now - timedelta(hours=1),
                    ends_at=now + timedelta(days=5),
                    status="active",
                    is_sponsored=False,
                    data_origin="pilot_dev_seed",
                ),
            ]
        )

    db.commit()
