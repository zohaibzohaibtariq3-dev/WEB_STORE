from datetime import datetime

from pydantic import Field

from app.models.enums import ReturnReason, ReturnStatus
from app.schemas.base import ORMModel, StrictRequest


class ReturnCreate(StrictRequest):
    order_item_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1)
    reason: ReturnReason
    description: str | None = Field(default=None, max_length=2000)


class ReturnDecision(StrictRequest):
    approve: bool
    admin_note: str | None = Field(default=None, max_length=1000)


class ReturnImageRead(ORMModel):
    id: int
    url: str


class ReturnRead(ORMModel):
    id: int
    order_id: int
    order_item_id: int
    quantity: int
    reason: ReturnReason
    description: str | None
    status: ReturnStatus
    admin_note: str | None
    created_at: datetime
    images: list[ReturnImageRead] = []
