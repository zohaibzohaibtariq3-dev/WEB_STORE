from datetime import datetime
from decimal import Decimal

from pydantic import Field, field_validator, model_validator

from app.models.enums import DiscountType
from app.schemas.base import MoneyAmount, ORMModel, PositiveMoney, StrictRequest


class PromoCodeCreate(StrictRequest):
    code: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    description: str | None = Field(default=None, max_length=255)
    discount_type: DiscountType
    discount_value: PositiveMoney
    max_discount_amount: MoneyAmount | None = None
    min_order_amount: MoneyAmount = Decimal("0")
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    usage_limit: int | None = Field(default=None, gt=0)
    per_user_limit: int | None = Field(default=None, gt=0)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()

    @model_validator(mode="after")
    def _checks(self):
        if self.discount_type == DiscountType.PERCENTAGE and self.discount_value > 100:
            raise ValueError("Percentage discount cannot exceed 100")
        if self.starts_at and self.expires_at and self.expires_at <= self.starts_at:
            raise ValueError("expires_at must be after starts_at")
        return self


class PromoCodeUpdate(StrictRequest):
    description: str | None = Field(default=None, max_length=255)
    discount_value: PositiveMoney | None = None
    max_discount_amount: MoneyAmount | None = None
    min_order_amount: MoneyAmount | None = None
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    usage_limit: int | None = Field(default=None, gt=0)
    per_user_limit: int | None = Field(default=None, gt=0)
    is_active: bool | None = None


class PromoCodeRead(ORMModel):
    id: int
    code: str
    description: str | None
    discount_type: DiscountType
    discount_value: Decimal
    max_discount_amount: Decimal | None
    min_order_amount: Decimal
    starts_at: datetime | None
    expires_at: datetime | None
    usage_limit: int | None
    per_user_limit: int | None
    used_count: int
    is_active: bool


class PromoValidateRequest(StrictRequest):
    code: str = Field(min_length=1, max_length=40)


class PromoValidateResponse(ORMModel):
    code: str
    valid: bool
    discount_amount: Decimal
    message: str
