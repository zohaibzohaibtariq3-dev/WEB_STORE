from datetime import date, datetime

from pydantic import Field

from app.models.enums import ShipmentStatus
from app.schemas.base import MoneyAmount, ORMModel, StrictRequest
from app.schemas.order import ShippingMethodRead, TrackingEventRead  # noqa: F401  (re-export)
from decimal import Decimal


class ShippingMethodCreate(StrictRequest):
    code: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=255)
    base_fee: MoneyAmount = Decimal("0")
    free_shipping_threshold: MoneyAmount | None = None
    estimated_days_min: int | None = Field(default=None, ge=0)
    estimated_days_max: int | None = Field(default=None, ge=0)
    is_active: bool = True


class ShipmentUpdate(StrictRequest):
    tracking_number: str | None = Field(default=None, max_length=100)
    courier_name: str | None = Field(default=None, max_length=80)
    estimated_delivery_date: date | None = None


class ShipmentStatusUpdate(StrictRequest):
    status: ShipmentStatus
    location: str | None = Field(default=None, max_length=160)
    description: str | None = None


class ShipmentRead(ORMModel):
    id: int
    order_id: int
    tracking_number: str | None
    courier_name: str | None
    status: ShipmentStatus
    estimated_delivery_date: date | None
    shipped_at: datetime | None
    delivered_at: datetime | None
    events: list[TrackingEventRead] = []
