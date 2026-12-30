"""India-ready Razorpay payment adapter (Order API + constant-time HMAC-SHA256 verification).

Never stores raw card details. Remains safely disabled unless PAYMENT_PROVIDER=razorpay
and both PAYMENT_KEY_ID and PAYMENT_KEY_SECRET are supplied via server-side environment vars.
"""

from __future__ import annotations

import hashlib
import hmac
from typing import Any, Dict, Optional

import httpx


def is_razorpay_configured(provider: str, key_id: str, key_secret: str) -> bool:
    return (provider or "").strip().lower() == "razorpay" and bool(key_id.strip()) and bool(key_secret.strip())


def create_razorpay_order(
    *,
    key_id: str,
    key_secret: str,
    amount_inr: int,
    receipt: str,
    notes: Optional[Dict[str, str]] = None,
    timeout_seconds: float = 15.0,
    transport: Optional[httpx.BaseTransport] = None,
) -> Dict[str, Any]:
    """Create a Razorpay order via official REST API (amount converted INR -> paise)."""
    if amount_inr <= 0:
        raise ValueError("Order amount must be greater than zero INR.")

    payload: Dict[str, Any] = {
        "amount": int(amount_inr) * 100,
        "currency": "INR",
        "receipt": receipt[:40],
        "notes": notes or {},
    }
    with httpx.Client(timeout=timeout_seconds, transport=transport) as client:
        resp = client.post(
            "https://api.razorpay.com/v1/orders",
            auth=(key_id, key_secret),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

    if "id" not in data:
        raise ValueError("Razorpay response did not include an order id.")
    return {
        "order_id": data["id"],
        "amount_paise": int(data.get("amount", payload["amount"])),
        "currency": data.get("currency", "INR"),
        "status": data.get("status", "created"),
    }


def verify_razorpay_signature(*, order_id: str, payment_id: str, signature: str, key_secret: str) -> bool:
    """Verify Razorpay Checkout callback signature using constant-time HMAC-SHA256."""
    if not (order_id and payment_id and signature and key_secret):
        return False
    message = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(key_secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def verify_razorpay_webhook_signature(*, raw_body: bytes, signature: str, webhook_secret: str) -> bool:
    """Verify X-Razorpay-Signature webhook header against raw request body."""
    if not (raw_body and signature and webhook_secret):
        return False
    expected = hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())
