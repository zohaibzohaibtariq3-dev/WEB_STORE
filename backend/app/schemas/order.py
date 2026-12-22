from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.models.enums import OrderStatus, PaymentMethodType, PaymentStatus, ShipmentStatus
from app.schemas.base import ORMModel, StrictRequest


class PaymentMethodRead(ORMModel):
    id: int
    code: str
    name: str
    type: PaymentMethodType
    instructions: str | None


class ShippingMethodRead(ORMModel):
    id: int
    code: str
    name: str
    description: str | None
    base_fee: Decimal
    free_shipping_threshold: Decimal | None
    estimated_days_min: int | None
    estimated_days_max: int | None


class CheckoutSummaryRequest(StrictRequest):
    address_id: int | None = Field(default=None, gt=0)
    shipping_method_code: str | None = None


class CheckoutSummary(ORMModel):
    """Everything here is computed on the server."""
    items: list["CheckoutItem"]
    subtotal: Decimal
    discount_amount: Decimal
    delivery_fee: Decimal
    total: Decimal
    currency: str
    promo_code: str | None = None
    issues: list[str] = []


class CheckoutItem(ORMModel):
    variant_id: int
    product_name: str
    color: str
    size: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class PlaceOrderRequest(StrictRequest):
    """extra='forbid': a client that sends total/price/discount fields gets a 422, not silent trust."""
    address_id: int = Field(gt=0)
    payment_method_code: str = Field(min_length=1, max_length=40)
    shipping_method_code: str = Field(min_length=1, max_length=40)
    idempotency_key: str = Field(min_length=8, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)


class OrderItemRead(ORMModel):
    id: int
    product_id: int | None
    variant_id: int | None
    product_name: str
    sku: str
    color_name: str
    size_name: str
    image_url: str | None
    quantity: int
    original_price: Decimal | None
    unit_price: Decimal
    line_discount: Decimal
    line_total: Decimal


class OrderStatusHistoryRead(ORMModel):
    from_status: OrderStatus | None
    to_status: OrderStatus
    note: str | None
    created_at: datetime


class OrderRead(ORMModel):
    id: int
    order_number: str
    status: OrderStatus
    payment_status: PaymentStatus
    currency: str
    subtotal: Decimal
    discount_amount: Decimal
    delivery_fee: Decimal
    total_amount: Decimal
    promo_code_snapshot: str | None
    shipping_address: dict
    notes: str | None
    created_at: datetime
    items: list[OrderItemRead]


class OrderListItem(ORMModel):
    id: int
    order_number: str
    status: OrderStatus
    payment_status: PaymentStatus
    total_amount: Decimal
    currency: str
    item_count: int = 0
    created_at: datetime


class OrderCancelRequest(StrictRequest):
    reason: str | None = Field(default=None, max_length=255)


class AdminOrderStatusUpdate(StrictRequest):
    status: OrderStatus
    note: str | None = Field(default=None, max_length=500)


class TrackingEventRead(ORMModel):
    status: ShipmentStatus
    location: str | None
    description: str | None
    occurred_at: datetime


class OrderTrackingRead(ORMModel):
    order_number: str
    order_status: OrderStatus
    history: list[OrderStatusHistoryRead]
    tracking_number: str | None = None
    courier_name: str | None = None
    shipment_status: ShipmentStatus | None = None
    estimated_delivery_date: date | None = None
    events: list[TrackingEventRead] = []
