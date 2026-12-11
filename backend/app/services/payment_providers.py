"""Payment provider abstraction.

Implemented and tested: `generic_hmac` — a provider-neutral webhook scheme (HMAC-SHA256 signature + timestamp
tolerance). It does NOT talk to a real gateway: it builds a checkout URL on your own payment page
(PAYMENT_CHECKOUT_BASE_URL) and verifies signed webhooks sent by whatever gateway/middleware you connect.

To add a real gateway (Stripe, PayPal, ...): write a class with `name`, `create_session()` and `parse_webhook()`
that follows the same interface, register it in PROVIDERS, and set PAYMENT_PROVIDER. Requires that gateway's credentials.

Env: PAYMENT_PROVIDER (default generic_hmac), PAYMENT_PROVIDER_SECRET (webhook signing secret),
PAYMENT_CHECKOUT_BASE_URL, WEBHOOK_TOLERANCE_SECONDS (default 300).
"""
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


class InvalidWebhook(Exception):
    pass


class ProviderNotConfigured(Exception):
    pass


@dataclass
class ProviderSession:
    provider_reference: str
    checkout_url: str


@dataclass
class WebhookEvent:
    event_id: str
    type: str  # payment.succeeded | payment.failed
    reference: str
    provider_reference: str | None
    amount: Decimal | None
    currency: str | None
    failure_reason: str | None
    payload: dict


class GenericHmacProvider:
    name = "generic_hmac"

    @staticmethod
    def secret() -> str | None:
        return os.getenv("PAYMENT_PROVIDER_SECRET") or None

    def is_configured(self) -> bool:
        return self.secret() is not None

    def create_session(self, payment, order) -> ProviderSession:
        base = os.getenv("PAYMENT_CHECKOUT_BASE_URL", "http://localhost:3000/pay").rstrip("/")
        return ProviderSession(provider_reference=f"sess_{payment.reference}",
                               checkout_url=f"{base}?reference={payment.reference}")

    @staticmethod
    def sign(secret: str, timestamp: int, raw_body: bytes) -> str:
        msg = str(timestamp).encode() + b"." + raw_body
        return hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()

    def parse_webhook(self, headers, raw_body: bytes) -> WebhookEvent:
        secret = self.secret()
        if secret is None:
            raise ProviderNotConfigured("Webhook secret is not configured")
        header = headers.get("x-signature", "")
        parts = dict(p.split("=", 1) for p in header.split(",") if "=" in p)
        try:
            ts = int(parts["t"])
            provided = parts["v1"]
        except (KeyError, ValueError):
            raise InvalidWebhook("Missing or malformed signature header")
        tolerance = int(os.getenv("WEBHOOK_TOLERANCE_SECONDS", "300"))
        if abs(time.time() - ts) > tolerance:
            raise InvalidWebhook("Signature timestamp outside tolerance")
        if not hmac.compare_digest(self.sign(secret, ts, raw_body), provided):
            raise InvalidWebhook("Signature mismatch")
        try:
            body = json.loads(raw_body)
            data = body["data"]
            amount = Decimal(str(data["amount"])) if data.get("amount") is not None else None
            return WebhookEvent(event_id=str(body["event_id"]), type=str(body["type"]), reference=str(data["reference"]),
                                provider_reference=data.get("provider_reference"), amount=amount,
                                currency=data.get("currency"), failure_reason=data.get("failure_reason"), payload=body)
        except (KeyError, TypeError, ValueError, InvalidOperation):
            raise InvalidWebhook("Malformed webhook payload")


PROVIDERS = {GenericHmacProvider.name: GenericHmacProvider()}


def get_provider(name: str | None = None):
    name = name or os.getenv("PAYMENT_PROVIDER", GenericHmacProvider.name)
    return PROVIDERS.get(name)
