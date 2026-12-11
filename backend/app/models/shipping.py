from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import TimestampMixin
from app.models.order import Order

SHIPMENT_STATUSES = ("pending", "processing", "shipped", "in_transit", "out_for_delivery", "delivered",
                     "delivery_failed", "returned_to_sender")
TERMINAL_SHIPMENT_STATUSES = ("delivered", "returned_to_sender")


class ShippingMethod(TimestampMixin, Base):
    __tablename__ = "shipping_methods"
    __table_args__ = (CheckConstraint("base_fee >= 0", name="ck_shipping_fee_nonneg"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    base_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    free_threshold: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # free when goods total >= this
    min_days: Mapped[int] = mapped_column(Integer, default=3)
    max_days: Mapped[int] = mapped_column(Integer, default=7)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Shipment(TimestampMixin, Base):
    __tablename__ = "shipments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="RESTRICT"), unique=True, index=True)
    method_code: Mapped[str] = mapped_column(String(30))   # snapshot of the chosen method
    method_name: Mapped[str] = mapped_column(String(80))
    shipping_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    courier_name: Mapped[str | None] = mapped_column(String(80))
    tracking_number: Mapped[str | None] = mapped_column(String(80), index=True)
    status: Mapped[str] = mapped_column(String(25), default="pending", index=True)
    estimated_delivery_date: Mapped[date | None] = mapped_column(Date)
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order: Mapped[Order] = relationship()
    events: Mapped[list["ShipmentTracking"]] = relationship(back_populates="shipment", cascade="all, delete-orphan",
                                                            order_by="ShipmentTracking.occurred_at, ShipmentTracking.id")


class ShipmentTracking(Base):
    __tablename__ = "shipment_tracking"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[int] = mapped_column(ForeignKey("shipments.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(25))
    location: Mapped[str | None] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(String(255))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_by = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    shipment: Mapped[Shipment] = relationship(back_populates="events")
