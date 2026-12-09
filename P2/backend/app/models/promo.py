from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import IdMixin, Money, TimestampMixin, enum_col, fk_col
from app.models.enums import DiscountType


class PromoCode(IdMixin, TimestampMixin, Base):
    __tablename__ = "promo_codes"
    __table_args__ = (
        CheckConstraint("code = upper(code)", name="code_uppercase"),
        CheckConstraint("discount_value > 0", name="value_positive"),
        CheckConstraint("discount_type <> 'percentage' OR discount_value <= 100", name="percent_max_100"),
        CheckConstraint("min_order_amount >= 0", name="min_order_non_negative"),
        CheckConstraint("usage_limit IS NULL OR usage_limit > 0", name="usage_limit_positive"),
        CheckConstraint("per_user_limit IS NULL OR per_user_limit > 0", name="per_user_limit_positive"),
        CheckConstraint("expires_at IS NULL OR starts_at IS NULL OR expires_at > starts_at",
                        name="valid_window"),
    )
    code: Mapped[str] = mapped_column(String(40), unique=True)
    description: Mapped[str | None] = mapped_column(String(255))
    discount_type: Mapped[DiscountType] = mapped_column(enum_col(DiscountType, "discount_type"))
    discount_value: Mapped[Decimal] = mapped_column(Money)
    max_discount_amount: Mapped[Decimal | None] = mapped_column(Money)  # cap for percentage codes
    min_order_amount: Mapped[Decimal] = mapped_column(Money, default=0, server_default="0")
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    usage_limit: Mapped[int | None] = mapped_column(Integer)
    per_user_limit: Mapped[int | None] = mapped_column(Integer)
    used_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class PromoCodeUsage(IdMixin, Base):
    __tablename__ = "promo_code_usages"
    __table_args__ = (UniqueConstraint("order_id", name="uq_promo_code_usages_order"),)
    promo_code_id: Mapped[int] = fk_col("promo_codes.id", ondelete="RESTRICT")
    user_id: Mapped[int] = fk_col("users.id", ondelete="CASCADE")
    order_id: Mapped[int] = fk_col("orders.id", ondelete="CASCADE", index=False)
    discount_amount: Mapped[Decimal] = mapped_column(Money)
    used_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
