from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, Money, TimestampMixin, enum_col, fk_col
from app.models.enums import ShipmentStatus


class ShippingMethod(IdMixin, TimestampMixin, Base):
    """Delivery fee configuration."""
    __tablename__ = "shipping_methods"
    __table_args__ = (
        CheckConstraint("base_fee >= 0", name="fee_non_negative"),
        CheckConstraint("free_shipping_threshold IS NULL OR free_shipping_threshold >= 0",
                        name="threshold_non_negative"),
        CheckConstraint("estimated_days_min IS NULL OR estimated_days_max IS NULL OR "
                        "estimated_days_min <= estimated_days_max", name="days_range"),
    )
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(String(255))
    base_fee: Mapped[Decimal] = mapped_column(Money, default=0, server_default="0")
    free_shipping_threshold: Mapped[Decimal | None] = mapped_column(Money)
    estimated_days_min: Mapped[int | None] = mapped_column(Integer)
    estimated_days_max: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class Shipment(IdMixin, TimestampMixin, Base):
    __tablename__ = "shipments"
    order_id: Mapped[int] = fk_col("orders.id", ondelete="CASCADE", unique=True)
    shipping_method_id: Mapped[int | None] = fk_col("shipping_methods.id", ondelete="SET NULL", nullable=True)
    tracking_number: Mapped[str | None] = mapped_column(String(100), index=True)
    courier_name: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[ShipmentStatus] = mapped_column(
        enum_col(ShipmentStatus, "shipment_status"), default=ShipmentStatus.PENDING, index=True)
    estimated_delivery_date: Mapped[date | None] = mapped_column(Date)
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order: Mapped["Order"] = relationship(back_populates="shipment")  # noqa: F821
    events: Mapped[list["ShipmentTracking"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan", passive_deletes=True,
        order_by="ShipmentTracking.occurred_at")


class ShipmentTracking(IdMixin, Base):
    __tablename__ = "shipment_tracking"
    shipment_id: Mapped[int] = fk_col("shipments.id", ondelete="CASCADE")
    status: Mapped[ShipmentStatus] = mapped_column(enum_col(ShipmentStatus, "tracking_status"))
    location: Mapped[str | None] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    shipment: Mapped[Shipment] = relationship(back_populates="events")
