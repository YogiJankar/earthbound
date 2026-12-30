"""Unit & API integration tests for optional Gemini/OpenAI and Razorpay adapters.

Uses httpx.MockTransport so zero live external API calls or real secrets are required.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

os.environ["EARTHBOUND_ENV"] = "testing"
os.environ["DATABASE_URL"] = "sqlite:///./test_adapters.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-adapters-at-least-32-chars-long"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.services.ai_provider import call_ai_provider
from app.services.payment_provider import (
    create_razorpay_order,
    verify_razorpay_signature,
    verify_razorpay_webhook_signature,
)


def _sample_params():
    return {
        "city_name": "Mumbai",
        "zone_name": "Marine Drive",
        "location_label": "Marine Drive Promenade (Candidate)",
        "category": "Heritage",
        "difficulty": "medium",
        "age_suitability": "all_ages",
        "duration_minutes": 25,
        "reward_xp": 200,
        "theme": "Art Deco Evening",
        "participant_count": 2,
    }


def _sample_llm_json(title="Art Deco Promenade Walk", xp=9999):
    return json.dumps(
        {
            "title": title,
            "story": "Spot coastal geometry from the public seafront walkway.",
            "description": "Guided heritage walk along public pavements.",
            "clues": ["Count the rounded balconies facing the bay."],
            "question": {
                "prompt": "Where should you pause to check clues?",
                "options": ["On the public promenade", "In the traffic lane", "On rooftops", "Inside private lobbies"],
                "correct_answer": "On the public promenade",
            },
            "instructions": "Stay on paved sidewalks.",
            "suggested_public_location": "Marine Drive Promenade",
            "completion_conditions": "Check-in + 1 question",
            "safety_considerations": "Public footpaths only.",
            "recommended_reward_xp": xp,
        }
    )


def test_gemini_adapter_parses_json_uses_header_and_clamps_xp():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["url"] = str(req.url)
        seen["key_header"] = req.headers.get("x-goog-api-key")
        assert "test-gemini-key" not in str(req.url)
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": f"```json\n{_sample_llm_json(xp=9999)}\n```"}]}}]},
        )

    payload, model, cost, err = call_ai_provider(
        provider="gemini",
        api_key="test-gemini-key",
        model="gemini-2.5-flash",
        timeout_seconds=5.0,
        params=_sample_params(),
        transport=httpx.MockTransport(handler),
    )
    assert err is None
    assert payload is not None
    assert model == "gemini-2.5-flash"
    assert cost > 0
    assert seen["key_header"] == "test-gemini-key"
    assert payload["recommended_reward_xp"] == 500  # clamped cleanly


def test_openai_adapter_and_error_fallback():
    def ok_handler(req: httpx.Request) -> httpx.Response:
        assert req.headers.get("Authorization") == "Bearer test-openai-key"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": _sample_llm_json(title="Bayfront Symmetry", xp=220)}}]},
        )

    payload, model, _cost, err = call_ai_provider(
        provider="openai",
        api_key="test-openai-key",
        model="",
        timeout_seconds=5.0,
        params=_sample_params(),
        transport=httpx.MockTransport(ok_handler),
    )
    assert err is None
    assert payload is not None and payload["title"] == "Bayfront Symmetry"
    assert model == "gpt-4o-mini"

    def fail_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "overloaded"})

    payload2, _, cost2, err2 = call_ai_provider(
        provider="openai",
        api_key="test-openai-key",
        model="gpt-4o-mini",
        timeout_seconds=5.0,
        params=_sample_params(),
        transport=httpx.MockTransport(fail_handler),
    )
    assert payload2 is None
    assert cost2 == 0.0
    assert err2 == "HTTPStatusError"


def test_razorpay_order_and_hmac_verification():
    def rzp_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        assert body["amount"] == 353900  # ₹3,539 -> paise
        assert body["currency"] == "INR"
        return httpx.Response(200, json={"id": "order_TEST12345", "amount": body["amount"], "currency": "INR", "status": "created"})

    order = create_razorpay_order(
        key_id="rzp_test_abc",
        key_secret="rzp_secret_xyz",
        amount_inr=3539,
        receipt="eb-camp-001",
        transport=httpx.MockTransport(rzp_handler),
    )
    assert order["order_id"] == "order_TEST12345"
    assert order["amount_paise"] == 353900

    valid_sig = hmac.new(
        b"rzp_secret_xyz",
        b"order_TEST12345|pay_TEST98765",
        hashlib.sha256,
    ).hexdigest()
    assert verify_razorpay_signature(
        order_id="order_TEST12345",
        payment_id="pay_TEST98765",
        signature=valid_sig,
        key_secret="rzp_secret_xyz",
    )
    assert not verify_razorpay_signature(
        order_id="order_TEST12345",
        payment_id="pay_TEST98765",
        signature="tampered" + valid_sig[8:],
        key_secret="rzp_secret_xyz",
    )

    raw = b'{"event":"payment.captured"}'
    wh_sig = hmac.new(b"wh_secret_123", raw, hashlib.sha256).hexdigest()
    assert verify_razorpay_webhook_signature(raw_body=raw, signature=wh_sig, webhook_secret="wh_secret_123")
    assert not verify_razorpay_webhook_signature(raw_body=raw, signature="bad", webhook_secret="wh_secret_123")


def test_integration_endpoints_unconfigured_return_clean_status():
    get_settings.cache_clear()
    from app.main import app

    try:
        with TestClient(app) as client:
            st = client.get("/api/v1/business/integrations/status")
            assert st.status_code == 200
            data = st.json()
            assert data["razorpay_configured"] is False
            assert data["sandbox_available"] is True

            wh = client.post("/api/v1/business/webhooks/razorpay", content=b"{}")
            assert wh.status_code == 503
    finally:
        db_file = Path("test_adapters.db")
        if db_file.exists():
            db_file.unlink()
