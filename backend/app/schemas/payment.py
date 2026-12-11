from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.models.enums import PaymentStatus, RefundStatus
from app.schemas.base import ORMModel, PositiveMoney, StrictRequest


class PaymentCreate(StrictRequest):
    order_id: int = Field(gt=0)
    payment_method_code: str = Field(min_length=1, max_length=40)


class PaymentRead(ORMModel):
    id: int
    reference: str
    order_id: int
    provider: str | None
    amount: Decimal
    currency: str
    status: PaymentStatus
    failure_reason: str | None
    paid_at: datetime | None
    created_at: datetime


class PaymentInitResponse(ORMModel):
    payment: PaymentRead
    checkout_url: str | None = None  # set by the gateway adapter for online payments


class RefundCreate(StrictRequest):
    payment_id: int = Field(gt=0)
    amount: PositiveMoney
    reason: str | None = Field(default=None, max_length=500)


class RefundDecision(StrictRequest):
    approve: bool
    note: str | None = Field(default=None, max_length=500)


class RefundRead(ORMModel):
    id: int
    payment_id: int
    order_id: int
    amount: Decimal
    reason: str | None
    status: RefundStatus
    created_at: datetime
    processed_at: datetime | None
