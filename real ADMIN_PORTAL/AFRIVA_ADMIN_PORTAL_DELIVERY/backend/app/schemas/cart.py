from decimal import Decimal

from pydantic import Field

from app.schemas.base import ORMModel, StrictRequest


class CartItemAdd(StrictRequest):
    """Only identifies WHAT is added. Prices/totals are never accepted from the client."""
    variant_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=99)


class CartItemUpdate(StrictRequest):
    quantity: int = Field(ge=1, le=99)


class CartItemRead(ORMModel):
    id: int
    variant_id: int
    product_id: int
    product_name: str
    product_slug: str
    image_url: str | None
    color: str
    size: str
    quantity: int
    unit_price: Decimal
    original_price: Decimal
    line_total: Decimal
    available_stock: int


class CartRead(ORMModel):
    items: list[CartItemRead]
    item_count: int
    subtotal: Decimal
    discount_amount: Decimal
    delivery_fee: Decimal
    total: Decimal
    promo_code: str | None = None
    issues: list[str] = []  # e.g. "Item X only has 2 left"


class ApplyPromoRequest(StrictRequest):
    code: str = Field(min_length=1, max_length=40)
