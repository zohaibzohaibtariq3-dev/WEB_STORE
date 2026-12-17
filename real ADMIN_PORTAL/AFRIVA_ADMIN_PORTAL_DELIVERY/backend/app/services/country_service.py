"""Country dataset loader: ISO 3166 names/codes from `pycountry`, dial codes from `phonenumbers`."""
import pycountry
import phonenumbers
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Country


def build_country_rows() -> list[dict]:
    rows = []
    for c in pycountry.countries:
        code = phonenumbers.country_code_for_region(c.alpha_2)
        rows.append({
            "name": c.name, "iso2": c.alpha_2, "iso3": c.alpha_3,
            "dial_code": f"+{code}" if code else None,  # 0 => no phone region for this territory
        })
    return rows


def load_countries(db: Session) -> int:
    """Idempotent upsert keyed by iso2. Returns number of rows processed."""
    rows = build_country_rows()
    stmt = insert(Country).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Country.iso2],
        set_={"name": stmt.excluded.name, "iso3": stmt.excluded.iso3, "dial_code": stmt.excluded.dial_code})
    db.execute(stmt)
    db.commit()
    return len(rows)
