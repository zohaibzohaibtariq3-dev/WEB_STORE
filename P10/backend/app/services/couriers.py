"""Courier abstraction. Today: tracking links only (no courier API is called).

To connect a real courier later, add a class with `name` and `tracking_url()` (plus whatever API calls you need)
and register it in COURIERS. Env: COURIER_TRACKING_URL_TEMPLATE (e.g. https://track.example.com/{tracking_number})
and/or COURIER_TRACKING_URLS as JSON {"TCS": "https://.../{tracking_number}"} for per-courier templates.
"""
import json
import os
from urllib.parse import quote


class ManualCourier:
    name = "manual"

    def __init__(self, template: str | None):
        self.template = template

    def tracking_url(self, tracking_number: str | None) -> str | None:
        if not tracking_number or not self.template:
            return None
        return self.template.replace("{tracking_number}", quote(tracking_number, safe=""))


COURIERS: dict[str, object] = {}


def _templates() -> dict[str, str]:
    try:
        return {k.lower(): v for k, v in json.loads(os.getenv("COURIER_TRACKING_URLS", "{}")).items()}
    except (ValueError, AttributeError):
        return {}


def resolve(courier_name: str | None):
    if courier_name and courier_name.lower() in COURIERS:
        return COURIERS[courier_name.lower()]
    template = _templates().get((courier_name or "").lower()) or os.getenv("COURIER_TRACKING_URL_TEMPLATE")
    return ManualCourier(template)


def tracking_url(courier_name: str | None, tracking_number: str | None) -> str | None:
    return resolve(courier_name).tracking_url(tracking_number)
