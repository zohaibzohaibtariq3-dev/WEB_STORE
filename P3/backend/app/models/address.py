from sqlalchemy import Boolean, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin, fk_col


class Address(IdMixin, TimestampMixin, Base):
    __tablename__ = "addresses"
    __table_args__ = (
        # at most one default address per user
        Index("uq_addresses_one_default_per_user", "user_id", unique=True,
              postgresql_where=text("is_default")),
    )
    user_id: Mapped[int] = fk_col("users.id", ondelete="CASCADE")
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    company_name: Mapped[str | None] = mapped_column(String(120))
    street_address: Mapped[str] = mapped_column(String(255))
    apartment: Mapped[str | None] = mapped_column(String(120))
    city: Mapped[str] = mapped_column(String(120))
    state: Mapped[str | None] = mapped_column(String(120))
    country_id: Mapped[int] = fk_col("countries.id", ondelete="RESTRICT")
    postal_code: Mapped[str] = mapped_column(String(20))
    phone_number: Mapped[str] = mapped_column(String(32))
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    user: Mapped["User"] = relationship(back_populates="addresses")  # noqa: F821
