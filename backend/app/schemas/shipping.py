import re
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.catalog import ORM

ShipmentStatus = Literal["pending", "processing", "shipped", "in_transit", "out_for_delivery", "delivered",
                         "delivery_failed", "returned_to_sender"]


class ShippingMethodCreate(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_-]{2,30}$")
    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = None
    base_fee: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    free_threshold: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    min_days: int = Field(default=3, ge=0, le=90)
    max_days: int = Field(default=7, ge=0, le=90)
    is_default: bool = False
    is_active: bool = True
    sort_order: int = 0

    @model_validator(mode="after")
    def _days(self):
        if self.max_days < self.min_days:
            raise ValueError("max_days must be >= min_days")
        return self

    model_config = ConfigDict(json_schema_extra={"example": {
        "code": "express", "name": "Express Delivery", "base_fee": "25.00", "free_threshold": "500.00",
        "min_days": 1, "max_days": 2}})


class ShippingMethodUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    description: Optional[str] = None
    base_fee: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    free_threshold: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    min_days: Optional[int] = Field(default=None, ge=0, le=90)
    max_days: Optional[int] = Field(default=None, ge=0, le=90)
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class ShippingMethodOut(ORM):
    id: int
    code: str
    name: str
    description: Optional[str]
    base_fee: Decimal
    free_threshold: Optional[Decimal]
    min_days: int
    max_days: int
    is_default: bool
    is_active: bool
    sort_order: int


class ShippingOptionOut(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    base_fee: Decimal
    free_threshold: Optional[Decimal] = None
    fee: Optional[Decimal] = Field(default=None, description="Fee for the current cart (checkout summary only)")
    estimated_days_min: int
    estimated_days_max: int
    is_default: bool = False


class ShipmentUpdate(BaseModel):
    courier_name: Optional[str] = Field(default=None, max_length=80)
    tracking_number: Optional[str] = Field(default=None, min_length=3, max_length=80)
    estimated_delivery_date: Optional[date] = None


class TrackingEventIn(BaseModel):
    status: ShipmentStatus
    location: Optional[str] = Field(default=None, max_length=160)
    description: Optional[str] = Field(default=None, max_length=255)
    occurred_at: Optional[datetime] = None

    model_config = ConfigDict(json_schema_extra={"example": {
        "status": "in_transit", "location": "Lahore hub", "description": "Arrived at sorting facility"}})


class TrackingEventOut(ORM):
    status: str
    location: Optional[str]
    description: Optional[str]
    occurred_at: datetime


class DeliveryOut(BaseModel):
    shipment_id: int
    order_id: int
    order_number: str
    order_status: str
    status: str
    method_code: str
    method_name: str
    shipping_fee: Decimal
    courier_name: Optional[str]
    tracking_number: Optional[str]
    tracking_url: Optional[str]
    estimated_delivery_date: Optional[date]
    shipped_at: Optional[datetime]
    delivered_at: Optional[datetime]
    events: list[TrackingEventOut]


class ShipmentListItem(ORM):
    id: int
    order_id: int
    status: str
    method_name: str
    courier_name: Optional[str]
    tracking_number: Optional[str]
    estimated_delivery_date: Optional[date]
    created_at: datetime
