from datetime import datetime
from decimal import Decimal

from sqlalchemy import (Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.catalog import TimestampMixin


class PromoCode(TimestampMixin, Base):
    __tablename__ = "promo_codes"
    __table_args__ = (
        CheckConstraint("discount_value > 0", name="ck_promo_value_positive"),
        CheckConstraint("discount_type IN ('percentage','fixed')", name="ck_promo_type"),
        CheckConstraint("discount_type != 'percentage' OR discount_value <= 100", name="ck_promo_percent_max"),
        CheckConstraint("used_count >= 0", name="ck_promo_used_nonneg"),
        CheckConstraint("code = upper(code)", name="ck_promo_code_uppercase"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)  # stored UPPERCASE
    description: Mapped[str | None] = mapped_column(Text)
    discount_type: Mapped[str] = mapped_column(String(12))  # percentage | fixed
    discount_value: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    min_order_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    max_discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # cap for percentage codes
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    usage_limit: Mapped[int | None] = mapped_column(Integer)
    used_count: Mapped[int] = mapped_column(Integer, default=0)
    per_user_limit: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class PromoCodeUsage(Base):
    __tablename__ = "promo_code_usages"

    id: Mapped[int] = mapped_column(primary_key=True)
    promo_code_id: Mapped[int] = mapped_column(ForeignKey("promo_codes.id", ondelete="RESTRICT"), index=True)
    # user_id type is inferred from users.id (int or UUID)
    user_id = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Phase 6 will add the FK to orders; kept as a plain nullable column until that table exists.
    order_id: Mapped[int | None] = mapped_column(Integer, index=True)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
