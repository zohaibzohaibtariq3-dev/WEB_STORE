from sqlalchemy import Boolean, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import TimestampMixin


class Address(TimestampMixin, Base):
    __tablename__ = "addresses"
    __table_args__ = (
        Index(
            "uq_addresses_one_default_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("is_default"),
            sqlite_where=text("is_default"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # user_id / country_id types are inferred from users.id / countries.id (Phase 2-3 tables)
    user_id = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    company_name: Mapped[str | None] = mapped_column(String(120))
    street_address: Mapped[str] = mapped_column(String(255))
    apartment: Mapped[str | None] = mapped_column(String(120))
    city: Mapped[str] = mapped_column(String(100))
    country_id = mapped_column(ForeignKey("countries.id", ondelete="RESTRICT"), index=True)
    postal_code: Mapped[str] = mapped_column(String(20))
    phone: Mapped[str] = mapped_column(String(25))
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped["User"] = relationship(back_populates="addresses")  # noqa: F821
