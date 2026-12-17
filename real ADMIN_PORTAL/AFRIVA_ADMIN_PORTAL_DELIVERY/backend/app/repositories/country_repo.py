from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Country


def list_countries(db: Session, q: str | None = None) -> list[Country]:
    stmt = select(Country).order_by(Country.name)
    if q:
        term = q.strip()
        like = f"%{term}%"
        stmt = stmt.where(or_(Country.name.ilike(like), Country.iso2 == term.upper(),
                              Country.iso3 == term.upper(), Country.dial_code.like(f"%{term.lstrip('+')}%")))
    return list(db.scalars(stmt))


def get_country(db: Session, country_id: int) -> Country | None:
    return db.get(Country, country_id)
