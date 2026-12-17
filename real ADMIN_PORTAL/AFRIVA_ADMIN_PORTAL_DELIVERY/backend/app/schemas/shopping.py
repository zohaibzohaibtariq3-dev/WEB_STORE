from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.catalog import ORM, ProductListItem

PHONE_RE = r"^\+?[0-9][0-9 ()\-]{6,19}$"
IdType = int | UUID


# ---------------- Promo codes ----------------
class PromoCreate(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9_-]{3,32}$")
    description: Optional[str] = None
    discount_type: Literal["percentage", "fixed"]
    discount_value: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    min_order_amount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=10, decimal_places=2)
    max_discount_amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    starts_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    usage_limit: Optional[int] = Field(default=None, ge=1)
    per_user_limit: Optional[int] = Field(default=None, ge=1)
    is_active: bool = True

    @model_validator(mode="after")
    def _check(self):
        if self.discount_type == "percentage" and self.discount_value > 100:
            raise ValueError("Percentage discount cannot exceed 100")
        if self.starts_at and self.expires_at and self.expires_at <= self.starts_at:
            raise ValueError("expires_at must be after starts_at")
        return self

    model_config = ConfigDict(json_schema_extra={"example": {
        "code": "WELCOME10", "discount_type": "percentage", "discount_value": "10",
        "min_order_amount": "50", "max_discount_amount": "30", "per_user_limit": 1, "usage_limit": 500}})


class PromoUpdate(BaseModel):
    description: Optional[str] = None
    discount_type: Optional[Literal["percentage", "fixed"]] = None
    discount_value: Optional[Decimal] = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    min_order_amount: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    max_discount_amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    starts_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    usage_limit: Optional[int] = Field(default=None, ge=1)
    per_user_limit: Optional[int] = Field(default=None, ge=1)
    is_active: Optional[bool] = None


class PromoOut(ORM):
    id: int
    code: str
    description: Optional[str]
    discount_type: str
    discount_value: Decimal
    min_order_amount: Decimal
    max_discount_amount: Optional[Decimal]
    starts_at: Optional[datetime]
    expires_at: Optional[datetime]
    usage_limit: Optional[int]
    used_count: int
    per_user_limit: Optional[int]
    is_active: bool


class PromoCodeIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)


class PromoValidateOut(BaseModel):
    code: str
    valid: bool = True
    discount_type: str
    discount_amount: Decimal
    message: str = "Promo code is valid"


# ---------------- Cart ----------------
class CartItemAdd(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1, le=100)
    color_id: Optional[int] = Field(default=None, description="Required when the product has variants")
    size_id: Optional[int] = Field(default=None, description="Required when the product has variants")

    model_config = ConfigDict(json_schema_extra={"example": {"product_id": 1, "quantity": 2, "color_id": 1, "size_id": 2}})


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=100)


class CartItemOut(BaseModel):
    id: int
    product_id: int
    variant_id: Optional[int]
    product_name: str
    slug: str
    image_url: Optional[str]
    color: Optional[str]
    size: Optional[str]
    quantity: int
    original_price: Decimal
    unit_price: Decimal
    line_total: Decimal
    available_stock: int
    in_stock: bool
    issue: Optional[str] = None


class CartPromoOut(BaseModel):
    code: str
    discount_type: str
    discount_amount: Decimal
    valid: bool
    message: Optional[str] = None


class CartOut(BaseModel):
    id: Optional[int]
    items: list[CartItemOut]
    item_count: int
    subtotal: Decimal
    product_discount: Decimal
    promo_discount: Decimal
    discount_total: Decimal
    delivery_fee: Decimal
    total: Decimal
    promo: Optional[CartPromoOut] = None
    has_issues: bool = False


# ---------------- Wishlist ----------------
class WishlistAdd(BaseModel):
    product_id: int


class MoveToCart(BaseModel):
    quantity: int = Field(default=1, ge=1, le=100)
    color_id: Optional[int] = None
    size_id: Optional[int] = None


class WishlistItemOut(BaseModel):
    product: ProductListItem
    added_at: datetime


class WishlistOut(BaseModel):
    items: list[WishlistItemOut]
    count: int
    message: Optional[str] = None


class WishlistCheck(BaseModel):
    product_id: int
    in_wishlist: bool


# ---------------- Addresses ----------------
class AddressIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    company_name: Optional[str] = Field(default=None, max_length=120)
    street_address: str = Field(min_length=3, max_length=255)
    apartment: Optional[str] = Field(default=None, max_length=120)
    city: str = Field(min_length=1, max_length=100)
    country_id: IdType
    postal_code: str = Field(min_length=2, max_length=20)
    phone: str = Field(pattern=PHONE_RE, description="7-20 digits, optional leading +, spaces/()/- allowed")
    is_default: bool = False

    model_config = ConfigDict(json_schema_extra={"example": {
        "first_name": "Zohaib", "last_name": "Tariq", "street_address": "House 12, Street 4", "city": "Islamabad",
        "country_id": 1, "postal_code": "44000", "phone": "+92 300 1234567", "is_default": True}})


class AddressUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    company_name: Optional[str] = Field(default=None, max_length=120)
    street_address: Optional[str] = Field(default=None, min_length=3, max_length=255)
    apartment: Optional[str] = Field(default=None, max_length=120)
    city: Optional[str] = Field(default=None, min_length=1, max_length=100)
    country_id: Optional[IdType] = None
    postal_code: Optional[str] = Field(default=None, min_length=2, max_length=20)
    phone: Optional[str] = Field(default=None, pattern=PHONE_RE)
    is_default: Optional[bool] = None


class AddressOut(ORM):
    id: int
    first_name: str
    last_name: str
    company_name: Optional[str]
    street_address: str
    apartment: Optional[str]
    city: str
    country_id: IdType
    postal_code: str
    phone: str
    is_default: bool
    created_at: datetime
