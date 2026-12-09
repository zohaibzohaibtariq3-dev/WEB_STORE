from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin


class Country(IdMixin, TimestampMixin, Base):
    """Populated from a maintained dataset (pycountry + phonenumbers) by the Phase 3 loader.
    Nothing is invented here: ids are database-generated, codes come from ISO 3166."""
    __tablename__ = "countries"
    __table_args__ = (CheckConstraint("char_length(iso2) = 2", name="iso2_len"),)

    name: Mapped[str] = mapped_column(String(120), index=True)
    iso2: Mapped[str] = mapped_column(String(2), unique=True)
    iso3: Mapped[str | None] = mapped_column(String(3), unique=True)
    dial_code: Mapped[str | None] = mapped_column(String(8))  # e.g. "+92"
