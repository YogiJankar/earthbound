"""Server-side LLM provider adapters (Gemini & OpenAI) for the EARTHBOUND AI Mission Engine.

All API credentials remain strictly on the backend. Providers are optional:
if disabled, unconfigured, rate-limited, or returning malformed output, callers
fall back cleanly to the deterministic template engine. Drafts produced here
are NEVER auto-published and always pass safety screening + human review.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional, Tuple

import httpx

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"

SYSTEM_PROMPT = (
    "You are a safe real-world city exploration mission designer for EARTHBOUND. "
    "Output ONLY a single JSON object with these keys: "
    "title (string), story (string), description (string), clues (array of 2-3 short strings), "
    "question (object with prompt string, options array of 4 strings, correct_answer string matching one option), "
    "instructions (string), suggested_public_location (string), completion_conditions (string), "
    "safety_considerations (string), recommended_reward_xp (integer 50-500). "
    "All missions MUST stay strictly on public pedestrian paths—never private property, "
    "railways, active roads, highways, construction sites, water edges, climbing, or digging."
)


def _strip_json_fences(raw: str) -> str:
    text = raw.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.S | re.I)
    return match.group(1).strip() if match else text


def _build_user_prompt(params: Dict[str, Any]) -> str:
    return (
        f"Design a safe exploration mission draft in {params['city_name']} ({params['zone_name']}). "
        f"Location hint: {params['location_label']}. "
        f"Category: {params['category']}. Difficulty: {params['difficulty']}. "
        f"Age suitability: {params['age_suitability']}. Duration: ~{params['duration_minutes']} minutes. "
        f"Participants: {params['participant_count']}. Target XP: {params['reward_xp']}. "
        f"Theme: {params['theme']}."
    )


def _validate_mission_json(data: Any, fallback_xp: int, location_label: str) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("AI provider returned non-object JSON.")

    title = str(data.get("title") or "").strip()
    description = str(data.get("description") or "").strip()
    if not title or not description:
        raise ValueError("AI draft missing required title or description.")

    raw_clues = data.get("clues")
    clues = [str(c).strip() for c in raw_clues if str(c).strip()] if isinstance(raw_clues, list) else []
    if not clues:
        clues = [f"Observe a safe public landmark inside {location_label} from the pavement."]

    q = data.get("question") if isinstance(data.get("question"), dict) else {}
    options = [str(o).strip() for o in (q.get("options") or []) if str(o).strip()]
    correct = str(q.get("correct_answer") or "").strip()
    if len(options) < 2 or correct not in options:
        options = [
            "Pause on a safe pavement before reading my screen",
            "Cross traffic while checking the map",
            "Enter private property for a closer photo",
            "Climb barriers for a better view",
        ]
        correct = options[0]
        prompt = f"Which safe exploration practice applies at {location_label}?"
    else:
        prompt = str(q.get("prompt") or f"Verify your clue at {location_label}:").strip()

    try:
        xp = int(data.get("recommended_reward_xp", fallback_xp))
    except (TypeError, ValueError):
        xp = fallback_xp
    xp = max(50, min(500, xp))

    return {
        "title": title[:160],
        "story": str(data.get("story") or description).strip()[:1000],
        "description": description[:1000],
        "clues": clues[:5],
        "question": {
            "prompt": prompt[:300],
            "options": options[:4],
            "correct_answer": correct,
        },
        "instructions": str(
            data.get("instructions") or f"Complete check-in safely from a public sidewalk at {location_label}."
        ).strip()[:500],
        "suggested_public_location": str(data.get("suggested_public_location") or location_label).strip()[:200],
        "completion_conditions": str(
            data.get("completion_conditions") or "Proximity check-in + 1 verified question."
        ).strip()[:300],
        "safety_considerations": str(
            data.get("safety_considerations")
            or "Public pedestrian paths only. Never trespass, climb, dig, or play while crossing roads."
        ).strip()[:500],
        "recommended_reward_xp": xp,
    }


def call_ai_provider(
    *,
    provider: str,
    api_key: str,
    model: str,
    timeout_seconds: float,
    params: Dict[str, Any],
    transport: Optional[httpx.BaseTransport] = None,
) -> Tuple[Optional[Dict[str, Any]], str, float, Optional[str]]:
    """Call configured Gemini or OpenAI REST API.

    Returns (validated_payload_or_none, model_used, estimated_cost_usd, error_reason_or_none).
    """
    norm_provider = (provider or "").strip().lower()
    if norm_provider not in {"gemini", "openai"} or not api_key:
        return None, "", 0.0, "provider_not_configured"

    user_prompt = _build_user_prompt(params)
    try:
        with httpx.Client(timeout=timeout_seconds, transport=transport) as client:
            if norm_provider == "gemini":
                chosen_model = model.strip() or DEFAULT_GEMINI_MODEL
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent"
                resp = client.post(
                    url,
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json={
                        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.6},
                    },
                )
                resp.raise_for_status()
                body = resp.json()
                raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
                est_cost = 0.001
            else:
                chosen_model = model.strip() or DEFAULT_OPENAI_MODEL
                url = "https://api.openai.com/v1/chat/completions"
                resp = client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": chosen_model,
                        "response_format": {"type": "json_object"},
                        "temperature": 0.6,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                body = resp.json()
                raw_text = body["choices"][0]["message"]["content"]
                est_cost = 0.002

        parsed = json.loads(_strip_json_fences(raw_text))
        validated = _validate_mission_json(parsed, int(params["reward_xp"]), params["location_label"])
        return validated, chosen_model, est_cost, None
    except (httpx.HTTPError, KeyError, IndexError, ValueError, json.JSONDecodeError) as exc:
        return None, model.strip(), 0.0, f"{type(exc).__name__}"
