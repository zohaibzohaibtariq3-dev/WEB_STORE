from datetime import datetime
from decimal import Decimal

from sqlalchemy import (CheckConstraint, DateTime, Index, Integer, String, Text,
                        UniqueConstraint)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, Money, TimestampMixin, enum_col, fk_col
from app.models.enums import OrderStatus, PaymentStatus
from sqlalchemy import func


class Order(IdMixin, TimestampMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_orders_user_idempotency"),
        CheckConstraint("subtotal >= 0 AND discount_amount >= 0 AND delivery_fee >= 0 AND total_amount >= 0",
                        name="amounts_non_negative"),
        CheckConstraint("discount_amount <= subtotal", name="discount_le_subtotal"),
        CheckConstraint("total_amount = subtotal - discount_amount + delivery_fee", name="total_consistent"),
        Index("ix_orders_user_created", "user_id", "created_at"),
    )
    order_number: Mapped[str] = mapped_column(String(32), unique=True)
    user_id: Mapped[int] = fk_col("users.id", ondelete="RESTRICT", index=False)
    status: Mapped[OrderStatus] = mapped_column(
        enum_col(OrderStatus, "order_status"), default=OrderStatus.PENDING, index=True)
    payment_status: Mapped[PaymentStatus] = mapped_column(
        enum_col(PaymentStatus, "order_payment_status"), default=PaymentStatus.PENDING, index=True)
    payment_method_id: Mapped[int] = fk_col("payment_methods.id", ondelete="RESTRICT")
    shipping_method_id: Mapped[int | None] = fk_col("shipping_methods.id", ondelete="SET NULL", nullable=True)
    promo_code_id: Mapped[int | None] = fk_col("promo_codes.id", ondelete="SET NULL", nullable=True)
    promo_code_snapshot: Mapped[str | None] = mapped_column(String(40))
    currency: Mapped[str] = mapped_column(String(3), default="USD", server_default="USD")
    subtotal: Mapped[Decimal] = mapped_column(Money)
    discount_amount: Mapped[Decimal] = mapped_column(Money, default=0, server_default="0")
    delivery_fee: Mapped[Decimal] = mapped_column(Money, default=0, server_default="0")
    total_amount: Mapped[Decimal] = mapped_column(Money)
    shipping_address: Mapped[dict] = mapped_column(JSONB)  # immutable snapshot at order time
    notes: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str | None] = mapped_column(String(80))
    cancellation_reason: Mapped[str | None] = mapped_column(String(255))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship()  # noqa: F821
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", passive_deletes=True)
    status_history: Mapped[list["OrderStatusHistory"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", passive_deletes=True,
        order_by="OrderStatusHistory.id")
    payments: Mapped[list["Payment"]] = relationship(back_populates="order")  # noqa: F821
    shipment: Mapped["Shipment | None"] = relationship(back_populates="order", uselist=False)  # noqa: F821


class OrderItem(IdMixin, Base):
    """Snapshot of product data at purchase time; survives product/variant deletion."""
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0 AND original_price >= 0 AND line_discount >= 0",
                        name="amounts_non_negative"),
        CheckConstraint("line_total = unit_price * quantity - line_discount", name="line_total_consistent"),
    )
    order_id: Mapped[int] = fk_col("orders.id", ondelete="CASCADE")
    product_id: Mapped[int | None] = fk_col("products.id", ondelete="SET NULL", nullable=True)
    variant_id: Mapped[int | None] = fk_col("product_variants.id", ondelete="SET NULL", nullable=True)
    product_name: Mapped[str] = mapped_column(String(200))
    sku: Mapped[str] = mapped_column(String(80))
    color_name: Mapped[str] = mapped_column(String(50))
    size_name: Mapped[str] = mapped_column(String(20))
    image_url: Mapped[str | None] = mapped_column(String(500))
    quantity: Mapped[int] = mapped_column(Integer)
    original_price: Mapped[Decimal] = mapped_column(Money)   # list price per unit
    unit_price: Mapped[Decimal] = mapped_column(Money)       # price actually charged per unit
    line_discount: Mapped[Decimal] = mapped_column(Money, default=0, server_default="0")  # promo share
    line_total: Mapped[Decimal] = mapped_column(Money)

    order: Mapped[Order] = relationship(back_populates="items")


class OrderStatusHistory(IdMixin, Base):
    __tablename__ = "order_status_history"
    order_id: Mapped[int] = fk_col("orders.id", ondelete="CASCADE")
    from_status: Mapped[OrderStatus | None] = mapped_column(enum_col(OrderStatus, "from_status"))
    to_status: Mapped[OrderStatus] = mapped_column(enum_col(OrderStatus, "to_status"))
    note: Mapped[str | None] = mapped_column(String(500))
    changed_by_user_id: Mapped[int | None] = fk_col("users.id", ondelete="SET NULL", nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    order: Mapped[Order] = relationship(back_populates="status_history")
