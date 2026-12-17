import itertools
import re

import phonenumbers
from phonenumbers import PhoneNumberFormat
from sqlalchemy import select

from app.models import Country

PASSWORD = "Str0ngPass1"
_n = itertools.count(1)


def country(db, iso2="PK") -> Country:
    return db.scalar(select(Country).where(Country.iso2 == iso2))


def phone_for(iso2="PK") -> str:
    return phonenumbers.format_number(phonenumbers.example_number(iso2), PhoneNumberFormat.E164)


def reg_payload(db, **over) -> dict:
    n = next(_n)
    pk = country(db)
    data = dict(email=f"shopper{n}@example.com", username=f"shopper{n}", brand_name="Test Brand",
                account_type="personal", country_id=pk.id, phone_number=phone_for("PK"),
                password=PASSWORD, confirm_password=PASSWORD)
    data.update(over)
    return data


def code_from(email) -> str:
    return re.search(r"\b(\d{6})\b", email.text).group(1)


def token_from(email) -> str:
    return re.search(r"token=([\w\-]+)", email.text).group(1)


def register(api, db, **over):
    payload = reg_payload(db, **over)
    return payload, api.post("/api/v1/auth/register", json=payload)


def verified_user(api, db, outbox, **over) -> dict:
    payload, r = register(api, db, **over)
    assert r.status_code == 201, r.text
    code = code_from(outbox[-1])
    v = api.post("/api/v1/auth/verify-email", json={"email": payload["email"], "code": code})
    assert v.status_code == 200, v.text
    return payload


def login(api, email, password=PASSWORD):
    return api.post("/api/v1/auth/login", json={"email": email, "password": password})


def logged_in(api, db, outbox, **over):
    """Returns (payload, tokens)."""
    payload = verified_user(api, db, outbox, **over)
    r = login(api, payload["email"], payload["password"])
    assert r.status_code == 200, r.text
    return payload, r.json()


def bearer(tokens) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}
