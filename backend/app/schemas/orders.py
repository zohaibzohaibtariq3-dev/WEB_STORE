from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ORM
from app.schemas.shipping import ShippingOptionOut
from app.schemas.shopping import AddressOut, CartOut, IdType

PaymentMethodCode = Literal["cod", "bank_transfer", "online"]
OrderStatus = Literal["pending", "confirmed", "processing", "shipped", "delivered", "cancelled", "returned", "refunded"]


# ---------------- Payments ----------------
class PaymentMethodOut(ORM):
    code: str
    name: str
    description: Optional[str]
    instructions: Optional[str]
    is_active: bool


class PaymentMethodUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=80)
    description: Optional[str] = None
    instructions: Optional[str] = None
    is_active: Optional[bool] = None


class PaymentOut(ORM):
    id: int
    order_id: int
    method_code: str
    provider: Optional[str]
    amount: Decimal
    currency: str
    status: str
    reference: str
    provider_reference: Optional[str]
    checkout_url: Optional[str]
    failure_reason: Optional[str]
    paid_at: Optional[datetime]
    created_at: datetime


class BankReferenceIn(BaseModel):
    transfer_reference: str = Field(min_length=3, max_length=120, description="Bank transaction / transfer reference")


class RejectIn(BaseModel):
    reason: str = Field(min_length=3, max_length=255)


class RefundCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    reason: Optional[str] = Field(default=None, max_length=255)


class RefundOut(ORM):
    id: int
    payment_id: int
    order_id: int
    amount: Decimal
    reason: Optional[str]
    status: str
    provider_reference: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]


class RefundComplete(BaseModel):
    provider_reference: Optional[str] = Field(default=None, max_length=120)


# ---------------- Orders ----------------
class OrderItemOut(ORM):
    id: int
    product_id: Optional[int]
    variant_id: Optional[int]
    product_name: str
    sku: Optional[str]
    color: Optional[str]
    size: Optional[str]
    image_url: Optional[str]
    original_price: Optional[Decimal]
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class StatusHistoryOut(ORM):
    from_status: Optional[str]
    to_status: str
    note: Optional[str]
    created_at: datetime


class OrderListItem(ORM):
    id: int
    order_number: str
    status: str
    payment_method: str
    payment_status: str
    total: Decimal
    currency: str
    item_count: int
    can_cancel: bool
    created_at: datetime


class OrderOut(OrderListItem):
    subtotal: Decimal
    product_discount: Optional[Decimal]
    promo_discount: Optional[Decimal]
    discount_total: Decimal
    delivery_fee: Decimal
    promo_code: Optional[str]
    shipping_address: dict[str, Any]
    notes: Optional[str]
    cancelled_at: Optional[datetime]
    cancel_reason: Optional[str]
    items: list[OrderItemOut]
    status_history: list[StatusHistoryOut]
    payment: Optional[PaymentOut]


class CancelIn(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=255)


class StatusUpdateIn(BaseModel):
    status: OrderStatus
    note: Optional[str] = Field(default=None, max_length=255)


class TrackingOut(BaseModel):
    order_number: str
    status: str
    payment_status: str
    history: list[StatusHistoryOut]


class ReorderSkipped(BaseModel):
    product_name: str
    reason: str


class ReorderOut(BaseModel):
    cart: CartOut
    added: int
    skipped: list[ReorderSkipped]


# ---------------- Checkout ----------------
class PlaceOrderIn(BaseModel):
    address_id: Optional[int] = Field(default=None, description="Defaults to your default address")
    payment_method: PaymentMethodCode
    shipping_method: Optional[str] = Field(default=None, max_length=30, description="Shipping method code; defaults to the default method")
    notes: Optional[str] = Field(default=None, max_length=500)

    model_config = ConfigDict(json_schema_extra={"example": {"address_id": 1, "payment_method": "cod"}})


class CheckoutSummaryOut(BaseModel):
    cart: CartOut
    address: Optional[AddressOut]
    payment_methods: list[PaymentMethodOut]
    shipping_methods: list[ShippingOptionOut] = []
    selected_shipping_method: Optional[str] = None
    ready: bool
    issues: list[str]
