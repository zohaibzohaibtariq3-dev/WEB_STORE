from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.catalog import ORM
from app.schemas.orders import RefundOut

ReturnReason = Literal["defective", "wrong_item", "not_as_described", "size_issue", "changed_mind", "other"]


class ReturnItemIn(BaseModel):
    order_item_id: int
    quantity: int = Field(ge=1, le=100)


class ReturnCreate(BaseModel):
    order_id: int
    reason: ReturnReason
    description: Optional[str] = Field(default=None, max_length=1000)
    items: list[ReturnItemIn] = Field(min_length=1, max_length=50)

    @field_validator("items")
    @classmethod
    def _unique(cls, v):
        ids = [i.order_item_id for i in v]
        if len(ids) != len(set(ids)):
            raise ValueError("Each order item may appear only once")
        return v

    model_config = ConfigDict(json_schema_extra={"example": {
        "order_id": 1, "reason": "size_issue", "description": "Too small", "items": [{"order_item_id": 1, "quantity": 1}]}})


class ReturnItemOut(ORM):
    order_item_id: int
    product_name: str
    color: Optional[str]
    size: Optional[str]
    unit_price: Decimal
    quantity: int


class ReturnImageOut(ORM):
    id: int
    url: str


class ReturnOut(ORM):
    id: int
    return_number: str
    order_id: int
    order_number: str
    status: str = Field(validation_alias="effective_status")
    reason: str
    description: Optional[str]
    admin_note: Optional[str]
    estimated_refund: Decimal
    items: list[ReturnItemOut]
    images: list[ReturnImageOut]
    refund: Optional[RefundOut]
    created_at: datetime
    updated_at: Optional[datetime]


class ReturnListItem(ORM):
    id: int
    return_number: str
    order_id: int
    order_number: str
    status: str = Field(validation_alias="effective_status")
    reason: str
    estimated_refund: Decimal
    created_at: datetime


class AdminNote(BaseModel):
    note: Optional[str] = Field(default=None, max_length=255)


class RejectReturn(BaseModel):
    note: str = Field(min_length=3, max_length=255)


class ReceiveReturn(BaseModel):
    restock: bool = Field(default=True, description="Put the returned items back into stock")
    note: Optional[str] = Field(default=None, max_length=255)


class EligibilityItem(BaseModel):
    order_item_id: int
    product_name: str
    color: Optional[str]
    size: Optional[str]
    ordered: int
    returnable: int


class EligibilityOut(BaseModel):
    order_id: int
    eligible: bool
    reason: Optional[str]
    window_days: int
    return_deadline: Optional[datetime]
    items: list[EligibilityItem]


class ReturnPolicyOut(BaseModel):
    window_days: int
    reasons: dict[str, str]
    max_images: int
    notes: str
