from datetime import datetime

from pydantic import Field

from app.schemas.base import ORMModel, StrictRequest
from app.schemas.product import ProductListItem


class WishlistAdd(StrictRequest):
    product_id: int = Field(gt=0)


class WishlistItemRead(ORMModel):
    id: int
    added_at: datetime
    product: ProductListItem


class WishlistRead(ORMModel):
    items: list[WishlistItemRead]
    total: int


class WishlistCheck(ORMModel):
    product_id: int
    is_wishlisted: bool


class WishlistMoveToCart(StrictRequest):
    variant_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=99)
