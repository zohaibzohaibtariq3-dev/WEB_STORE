from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, Money, TimestampMixin, enum_col, fk_col
from app.models.enums import PaymentMethodType, PaymentStatus, RefundStatus


class PaymentMethod(IdMixin, TimestampMixin, Base):
    """Catalog of accepted methods. No card data is ever stored anywhere in this schema."""
    __tablename__ = "payment_methods"
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    type: Mapped[PaymentMethodType] = mapped_column(enum_col(PaymentMethodType, "payment_method_type"))
    instructions: Mapped[str | None] = mapped_column(Text)  # e.g. bank account details for transfers
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class Payment(IdMixin, TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        UniqueConstraint("provider", "provider_reference", name="uq_payments_provider_ref"),
    )
    reference: Mapped[str] = mapped_column(String(64), unique=True)  # our own reference
    order_id: Mapped[int] = fk_col("orders.id", ondelete="RESTRICT")
    payment_method_id: Mapped[int] = fk_col("payment_methods.id", ondelete="RESTRICT")
    provider: Mapped[str | None] = mapped_column(String(40))
    provider_reference: Mapped[str | None] = mapped_column(String(120))
    amount: Mapped[Decimal] = mapped_column(Money)
    currency: Mapped[str] = mapped_column(String(3), default="USD", server_default="USD")
    status: Mapped[PaymentStatus] = mapped_column(
        enum_col(PaymentStatus, "payment_status"), default=PaymentStatus.PENDING, index=True)
    failure_reason: Mapped[str | None] = mapped_column(String(255))
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    provider_payload: Mapped[dict | None] = mapped_column(JSONB)  # verified webhook data only

    order: Mapped["Order"] = relationship(back_populates="payments")  # noqa: F821
    payment_method: Mapped[PaymentMethod] = relationship()
    refunds: Mapped[list["Refund"]] = relationship(back_populates="payment")


class PaymentWebhookEvent(IdMixin, Base):
    """Raw inbound provider events: signature-verified, deduplicated by (provider, event_id)."""
    __tablename__ = "payment_webhook_events"
    __table_args__ = (UniqueConstraint("provider", "event_id", name="uq_webhook_events_provider_event"),)
    provider: Mapped[str] = mapped_column(String(40))
    event_id: Mapped[str] = mapped_column(String(120))
    event_type: Mapped[str] = mapped_column(String(80))
    payload: Mapped[dict] = mapped_column(JSONB)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Refund(IdMixin, TimestampMixin, Base):
    __tablename__ = "refunds"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)
    payment_id: Mapped[int] = fk_col("payments.id", ondelete="RESTRICT")
    order_id: Mapped[int] = fk_col("orders.id", ondelete="RESTRICT")
    return_request_id: Mapped[int | None] = fk_col("return_requests.id", ondelete="SET NULL", nullable=True)
    amount: Mapped[Decimal] = mapped_column(Money)
    reason: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[RefundStatus] = mapped_column(
        enum_col(RefundStatus, "refund_status"), default=RefundStatus.REQUESTED, index=True)
    provider_refund_id: Mapped[str | None] = mapped_column(String(120))
    requested_by_user_id: Mapped[int | None] = fk_col("users.id", ondelete="SET NULL", nullable=True)
    processed_by_user_id: Mapped[int | None] = fk_col("users.id", ondelete="SET NULL", nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    payment: Mapped[Payment] = relationship(back_populates="refunds")
