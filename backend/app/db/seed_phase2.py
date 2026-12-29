"""Idempotent Phase 2 seed data: reusable mission templates & stages for Mumbai pilot missions."""

from sqlalchemy.orm import Session

from app.db.models import Mission, MissionStage, MissionTemplate
from app.services.game_engine import normalize_answer, sha256_text


def seed_phase2_data(db: Session) -> None:
    # 1. Reusable Mission Templates
    templates_spec = [
        ("geo_plus_mcq", "Proximity + Multiple Choice", "gps_plus_mcq", "Player checks in at the public zone then answers a geography/landmark MCQ."),
        ("geo_plus_text_clue", "Proximity + Detective Text Clue", "gps_plus_text_clue", "Player inspects a public landmark and enters a normalized keyword answer."),
        ("geo_plus_qr", "Proximity + QR Checkpoint", "gps_plus_qr", "Player scans an approved physical/event QR code with replay prevention."),
        ("geo_plus_photo_clue", "Proximity + Moderated Photo Evidence", "image_evidence", "Player uploads safe public-space photo evidence reviewed by a moderator."),
        ("time_based_walk", "Time-Based Safe Walk", "time_based", "Requires a minimum elapsed dwell time between check-in and submission."),
    ]
    for slug, name, vtype, desc in templates_spec:
        if not db.query(MissionTemplate).filter(MissionTemplate.slug == slug).first():
            db.add(
                MissionTemplate(
                    slug=slug,
                    name=name,
                    verification_type=vtype,
                    description=desc,
                    config_schema={"requires_proximity": True, "anti_cheat_velocity": True},
                )
            )
    db.flush()

    # 2. Populate stages for any seeded mission missing stages
    stage_definitions = {
        "Arc of the Arabian Sea": [
            dict(
                stage_order=1,
                title="Promenade Proximity Check-In",
                prompt_text="Confirm you are safely on the Marine Drive pedestrian promenade (stay clear of traffic).",
                hint_text="Check in within 180m of the Marine Drive candidate marker, or use Dev Simulate Proximity indoors.",
                verification_type="geo_proximity",
                config_json={"min_dwell_seconds": 0},
                requires_manual_review=False,
            ),
            dict(
                stage_order=2,
                title="Horizon Bearing Question",
                prompt_text="Standing along the curve of Marine Drive facing the open Arabian Sea, which compass direction are you looking toward?",
                hint_text="Think about where the sun sets over Mumbai's coastline.",
                verification_type="mcq",
                config_json={
                    "options": ["North", "East", "West", "South-East"],
                    "correct_hash": sha256_text(normalize_answer("West")),
                    "dev_demo_answer": "West",
                },
                requires_manual_review=False,
            ),
        ],
        "Real-World Detective: Stone & Clocktower": [
            dict(
                stage_order=1,
                title="Fort Precinct Check-In",
                prompt_text="Arrive on the public sidewalk inside the Fort Heritage Precinct candidate zone.",
                hint_text="Remain on public pavements only.",
                verification_type="geo_proximity",
                config_json={"min_dwell_seconds": 0},
                requires_manual_review=False,
            ),
            dict(
                stage_order=2,
                title="Decode the Heritage Cipher",
                prompt_text="Name the famous Mumbai coastal architectural style paired with Victorian Gothic across South Mumbai (2 words).",
                hint_text="Think geometric 1930s sunburst facades along Marine Drive & Oval Maidan.",
                verification_type="text_answer",
                config_json={
                    "accepted_hashes": [
                        sha256_text(normalize_answer("Art Deco")),
                        sha256_text(normalize_answer("artdeco")),
                    ],
                    "dev_demo_answer": "Art Deco",
                },
                requires_manual_review=False,
            ),
        ],
        "Coastal Stride Walking Challenge": [
            dict(
                stage_order=1,
                title="Bandstand Promenade Check-In",
                prompt_text="Check in safely on the paved Bandra Bandstand walkway (never climb coastal rocks).",
                hint_text="Within 160m of the Bandstand marker.",
                verification_type="geo_proximity",
                config_json={"min_dwell_seconds": 0},
                requires_manual_review=False,
            ),
            dict(
                stage_order=2,
                title="Scan Sponsored Checkpoint QR",
                prompt_text="Enter or scan the example campaign QR code displayed at the public trail checkpoint.",
                hint_text="Dev Sandbox Demo QR code: EB-BANDRA-2026",
                verification_type="qr",
                config_json={
                    "qr_hash": sha256_text(normalize_answer("EB-BANDRA-2026")),
                    "dev_demo_answer": "EB-BANDRA-2026",
                    "allow_multi_user": True,
                },
                requires_manual_review=False,
            ),
        ],
        "Latitude & Lakefront Optics": [
            dict(
                stage_order=1,
                title="Powai Lakefront Check-In",
                prompt_text="Check in along the designated public walking trail at Powai Lakefront Park.",
                hint_text="Stay well clear of the water edge.",
                verification_type="geo_proximity",
                config_json={"min_dwell_seconds": 0},
                requires_manual_review=False,
            ),
            dict(
                stage_order=2,
                title="Basin Geography MCQ",
                prompt_text="Which natural elevated forest reserve borders the northern hills overlooking Powai Lake?",
                hint_text="Mumbai's famous urban national park.",
                verification_type="mcq",
                config_json={
                    "options": ["Sundarbans", "Sanjay Gandhi National Park", "Gir Forest", "Kaziranga"],
                    "correct_hash": sha256_text(normalize_answer("Sanjay Gandhi National Park")),
                    "dev_demo_answer": "Sanjay Gandhi National Park",
                },
                requires_manual_review=False,
            ),
        ],
        "Secret Agent Network: Signal at Upvan": [
            dict(
                stage_order=1,
                title="Upvan Perimeter Check-In",
                prompt_text="Check in along the daytime public promenade around Upvan Lake, Thane.",
                hint_text="Within 170m of the Upvan Lakefront marker.",
                verification_type="geo_proximity",
                config_json={"min_dwell_seconds": 0},
                requires_manual_review=False,
            ),
            dict(
                stage_order=2,
                title="Submit Squad Signal Photo",
                prompt_text="Upload a safe outdoor photo of the lakefront promenade signage (avoid capturing people's faces).",
                hint_text="Because this is a high-XP challenge (+420 XP), human moderation verifies evidence before XP payout.",
                verification_type="image_evidence",
                config_json={"allowed_types": ["image/jpeg", "image/png", "image/webp"]},
                requires_manual_review=True,
            ),
        ],
        "Urban Symmetry Photo Study": [
            dict(
                stage_order=1,
                title="Fort Walkway Check-In",
                prompt_text="Check in safely from a public footpath inside the Fort district.",
                hint_text="Do not stand in roadways to frame photos.",
                verification_type="geo_proximity",
                config_json={"min_dwell_seconds": 0},
                requires_manual_review=False,
            ),
            dict(
                stage_order=2,
                title="Architectural Symmetry Photo",
                prompt_text="Submit an outdoor symmetry photo taken from a public pavement. A moderator reviews it before awarding XP.",
                hint_text="Duplicate images across submissions are automatically flagged by SHA-256 hash.",
                verification_type="image_evidence",
                config_json={"allowed_types": ["image/jpeg", "image/png", "image/webp"]},
                requires_manual_review=True,
            ),
        ],
    }

    for mission in db.query(Mission).all():
        existing_stages = db.query(MissionStage).filter(MissionStage.mission_id == mission.id).count()
        if existing_stages > 0:
            continue
        defs = stage_definitions.get(mission.title)
        if not defs:
            continue
        for spec in defs:
            db.add(MissionStage(mission_id=mission.id, **spec))

    db.commit()
