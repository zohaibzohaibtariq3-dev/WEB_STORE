import pytest
from sqlalchemy import func, select

from app.models import Country
from app.services.country_service import load_countries
from app.tests.helpers import country, phone_for
from app.utils.exceptions import ValidationFailedError
from app.utils.phone import normalize_phone


def test_dataset_loaded_from_real_sources(db):
    assert db.scalar(select(func.count()).select_from(Country).where(Country.iso2 == func.upper(Country.iso2))) >= 240
    pk = country(db)
    assert (pk.name, pk.iso3, pk.dial_code) == ("Pakistan", "PAK", "+92")
    assert country(db, "US").dial_code == "+1"
    assert country(db, "AQ").dial_code is None  # territory without a phone region: not invented


def test_loader_is_idempotent(db):
    cond = (Country.iso2.op("GLOB")("[A-Z][A-Z]") if db.bind.dialect.name == "sqlite"
            else Country.iso2.op("~")("^[A-Z]{2}$"))
    before = db.scalar(select(func.count()).select_from(Country).where(cond))
    assert load_countries(db) == load_countries(db)
    after = db.scalar(select(func.count()).select_from(Country).where(cond))
    assert before == after


def test_list_and_search_endpoints(api):
    all_ = api.get("/api/v1/countries").json()
    assert len(all_) >= 240 and {"id", "name", "iso2", "iso3", "dial_code"} <= set(all_[0])
    assert any(c["iso2"] == "PK" for c in api.get("/api/v1/countries", params={"q": "pak"}).json())
    assert [c["iso2"] for c in api.get("/api/v1/countries", params={"q": "us"}).json() if c["iso2"] == "US"]
    assert any(c["iso2"] == "PK" for c in api.get("/api/v1/countries", params={"q": "+92"}).json())
    assert api.get("/api/v1/countries", params={"q": "zzzzzz"}).json() == []


def test_get_country_by_id(api, db):
    pk = country(db)
    assert api.get(f"/api/v1/countries/{pk.id}").json()["name"] == "Pakistan"
    r = api.get("/api/v1/countries/99999999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_phone_normalisation_and_validation():
    assert normalize_phone(phone_for("PK"), "PK") == phone_for("PK")
    assert normalize_phone("+1 650-253-0000", "US") == "+16502530000"
    for bad, iso in [("abc", "PK"), ("123", "PK"), (phone_for("US"), "PK")]:
        with pytest.raises(ValidationFailedError):
            normalize_phone(bad, iso)
