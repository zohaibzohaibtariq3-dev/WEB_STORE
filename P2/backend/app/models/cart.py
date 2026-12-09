from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin, fk_col


class Cart(IdMixin, TimestampMixin, Base):
    """One persistent cart per user. Totals are always computed server-side, never stored."""
    __tablename__ = "carts"
    user_id: Mapped[int] = fk_col("users.id", ondelete="CASCADE", unique=True)
    promo_code_id: Mapped[int | None] = fk_col("promo_codes.id", ondelete="SET NULL", nullable=True)

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart", cascade="all, delete-orphan", passive_deletes=True)
    promo_code: Mapped["PromoCode | None"] = relationship()  # noqa: F821


class CartItem(IdMixin, Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "variant_id", name="uq_cart_items_variant"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
    )
    cart_id: Mapped[int] = fk_col("carts.id", ondelete="CASCADE")
    variant_id: Mapped[int] = fk_col("product_variants.id", ondelete="CASCADE")
    quantity: Mapped[int] = mapped_column(Integer)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    cart: Mapped[Cart] = relationship(back_populates="items")
    variant: Mapped["ProductVariant"] = relationship()  # noqa: F821
