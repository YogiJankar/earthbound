"""Server-side AI Mission Engine with safety keyword screening, exclusion-zone validation, and mandatory human approval."""

from __future__ import annotations

from typing import List, Tuple

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Location
from app.services.ai_provider import call_ai_provider
from app.services.game_engine import haversine_meters

UNSAFE_KEYWORDS = [
    "railway",
    "rail track",
    "train track",
    "highway",
    "expressway",
    "active road",
    "construction site",
    "trespass",
    "private property",
    "climb",
    "dig ",
    "excavat",
    "restricted area",
    "manhole",
    "rooftop",
]


def scan_safety_keywords(text_blob: str) -> List[str]:
    lower = f" {text_blob.lower()} "
    hits = []
    for kw in UNSAFE_KEYWORDS:
        if kw in lower:
            hits.append(f"unsafe_keyword:{kw.strip()}")
    return hits


def validate_location_safety(db: Session, location: Location | None) -> Tuple[bool, List[str]]:
    if not location:
        return True, ["no_specific_location_attached"]
    warnings: List[str] = []
    if location.is_exclusion_zone:
        warnings.append("location_is_exclusion_zone")
        return False, warnings

    # Check proximity to any restricted exclusion zone in the same city
    exclusions = (
        db.query(Location)
        .filter(Location.city_id == location.city_id, Location.is_exclusion_zone.is_(True))
        .all()
    )
    for ex in exclusions:
        dist = haversine_meters(location.lat, location.lng, ex.lat, ex.lng)
        if dist < ex.proximity_radius_m:
            warnings.append(f"near_exclusion_zone:{ex.name} ({round(dist)}m)")
            return False, warnings
    return True, warnings


def generate_mission_draft(
    db: Session,
    *,
    city_name: str,
    zone_name: str,
    category: str,
    difficulty: str,
    age_suitability: str,
    duration_minutes: int,
    reward_xp: int,
    theme: str,
    participant_count: int,
    location: Location | None,
    transport=None,
) -> dict:
    """Generate a structured mission draft. Uses Gemini/OpenAI if configured, else clearly labelled rule-based dev fallback."""
    settings = get_settings()
    safe_theme = theme.strip() or f"{zone_name} Discovery"
    location_label = location.name if location else f"{zone_name} Public Promenade ({city_name})"
    xp_rec = max(80, min(500, reward_xp))
    if difficulty == "hard":
        xp_rec = max(xp_rec, 300)
    elif difficulty == "medium":
        xp_rec = max(xp_rec, 180)

    provider = "rule_based_dev_fallback"
    model = "deterministic-template-v1"
    est_cost = 0.0
    fallback_reason = None
    payload = None

    if settings.ai_provider.strip().lower() in {"gemini", "openai"} and settings.ai_api_key:
        live_payload, live_model, live_cost, err_reason = call_ai_provider(
            provider=settings.ai_provider,
            api_key=settings.ai_api_key,
            model=settings.ai_model,
            timeout_seconds=settings.ai_timeout_seconds,
            params={
                "city_name": city_name,
                "zone_name": zone_name,
                "location_label": location_label,
                "category": category,
                "difficulty": difficulty,
                "age_suitability": age_suitability,
                "duration_minutes": duration_minutes,
                "reward_xp": reward_xp,
                "theme": safe_theme,
                "participant_count": participant_count,
            },
            transport=transport,
        )
        if live_payload:
            payload = live_payload
            provider = settings.ai_provider.strip().lower()
            model = live_model
            est_cost = live_cost
            payload["provider_note"] = (
                f"Generated via server-side {provider} ({model}). "
                "MANDATORY: Requires safety verification & human administrator approval before publication."
            )
        else:
            fallback_reason = err_reason

    if payload is None:
        reason_suffix = f" (live provider fallback: {fallback_reason})" if fallback_reason else ""
        payload = {
            "title": f"{safe_theme}: {zone_name} Trail",
            "story": (
                f"An exploration dispatch has arrived for {city_name}. "
                f"Your {'team' if participant_count > 1 else 'solo'} objective is to navigate safely around {zone_name} "
                f"and piece together public clues centered on {safe_theme}."
            ),
            "description": (
                f"{category} mission in {zone_name}, {city_name} tailored for {age_suitability.replace('_', ' ')} "
                f"(~{duration_minutes} min, {participant_count} participant(s))."
            ),
            "clues": [
                f"Start at an open public walkway inside {zone_name} and note visible architectural symmetry or signage.",
                f"Look for a landmark connected to '{safe_theme}' without stepping off the pedestrian pavement.",
            ],
            "question": {
                "prompt": f"Which safe exploration practice applies when completing a mission in {zone_name}?",
                "options": [
                    "Pause on a safe pavement before reading my screen",
                    "Cross traffic while checking the map",
                    "Enter private property for a closer photo",
                    "Climb barriers for a better view",
                ],
                "correct_answer": "Pause on a safe pavement before reading my screen",
            },
            "instructions": (
                f"Arrive safely at {location.name if location else zone_name}, complete the proximity check-in, "
                "and answer the verification question from a public sidewalk."
            ),
            "suggested_public_location": location_label,
            "completion_conditions": "Proximity check-in + 1 verified landmark/safety question.",
            "safety_considerations": (
                "Public pedestrian paths only. Never trespass, dig, climb structures, enter active roadways, "
                "or play near railway corridors. Pause safely before looking at your device."
            ),
            "recommended_reward_xp": xp_rec,
            "provider_note": (
                f"Generated using rule-based dev fallback{reason_suffix}. "
                "MANDATORY: Requires human administrator approval before publication."
            ),
        }

    combined_text = " ".join(
        [
            safe_theme,
            category,
            payload.get("title", ""),
            payload.get("story", ""),
            payload.get("description", ""),
            payload.get("instructions", ""),
            " ".join(payload.get("clues", [])),
        ]
    )
    keyword_warnings = scan_safety_keywords(combined_text)
    if fallback_reason:
        keyword_warnings.append(f"ai_fallback:{fallback_reason}")
    geo_valid, geo_warnings = validate_location_safety(db, location)

    return {
        "provider": provider,
        "model": model,
        "estimated_cost_usd": est_cost,
        "generated_payload": payload,
        "safety_warnings": keyword_warnings + geo_warnings,
        "geo_valid": geo_valid,
    }
