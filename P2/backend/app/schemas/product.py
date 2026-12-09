from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import Gender, ProductStatus
from app.schemas.base import MoneyAmount, ORMModel, Slug, StrictRequest
from app.schemas.catalog import BrandRead, CategoryRead, ColorRead, DressStyleRead, SizeRead


class VariantCreate(StrictRequest):
    color_id: int = Field(gt=0)
    size_id: int = Field(gt=0)
    sku: str = Field(min_length=1, max_length=80)
    stock_quantity: int = Field(ge=0)
    price_override: MoneyAmount | None = None
    is_active: bool = True


class VariantUpdate(StrictRequest):
    sku: str | None = Field(default=None, min_length=1, max_length=80)
    stock_quantity: int | None = Field(default=None, ge=0)
    price_override: MoneyAmount | None = None
    is_active: bool | None = None


class VariantRead(ORMModel):
    id: int
    sku: str
    stock_quantity: int
    price_override: Decimal | None
    is_active: bool
    color: ColorRead
    size: SizeRead


class ProductImageRead(ORMModel):
    id: int
    url: str
    alt_text: str | None
    sort_order: int
    is_primary: bool


class ProductCreate(StrictRequest):
    """Images are uploaded separately (multipart) after the product exists."""
    name: str = Field(min_length=1, max_length=200)
    slug: Slug | None = None
    description: str | None = None
    price: MoneyAmount
    discounted_price: MoneyAmount | None = None
    sku: str = Field(min_length=1, max_length=64)
    category_id: int = Field(gt=0)
    brand_id: int = Field(gt=0)
    dress_style_id: int | None = Field(default=None, gt=0)
    gender: Gender = Gender.UNISEX
    status: ProductStatus = ProductStatus.DRAFT
    is_featured: bool = False
    is_new_arrival: bool = False
    is_top_selling: bool = False
    variants: list[VariantCreate] = Field(min_length=1)

    @model_validator(mode="after")
    def _checks(self):
        if self.discounted_price is not None and self.discounted_price > self.price:
            raise ValueError("discounted_price cannot exceed price")
        combos = [(v.color_id, v.size_id) for v in self.variants]
        if len(combos) != len(set(combos)):
            raise ValueError("Duplicate color/size variant")
        skus = [v.sku for v in self.variants]
        if len(skus) != len(set(skus)):
            raise ValueError("Duplicate variant SKU")
        return self


class ProductUpdate(StrictRequest):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    slug: Slug | None = None
    description: str | None = None
    price: MoneyAmount | None = None
    discounted_price: MoneyAmount | None = None
    sku: str | None = Field(default=None, min_length=1, max_length=64)
    category_id: int | None = Field(default=None, gt=0)
    brand_id: int | None = Field(default=None, gt=0)
    dress_style_id: int | None = Field(default=None, gt=0)
    gender: Gender | None = None
    status: ProductStatus | None = None
    is_featured: bool | None = None
    is_new_arrival: bool | None = None
    is_top_selling: bool | None = None

    @model_validator(mode="after")
    def _checks(self):
        if self.price is not None and self.discounted_price is not None and self.discounted_price > self.price:
            raise ValueError("discounted_price cannot exceed price")
        return self


class ProductListItem(ORMModel):
    id: int
    name: str
    slug: str
    price: Decimal
    discounted_price: Decimal | None
    average_rating: Decimal
    total_reviews: int
    is_new_arrival: bool
    is_featured: bool
    is_top_selling: bool
    primary_image_url: str | None = None
    in_stock: bool = True


class ProductRead(ORMModel):
    id: int
    name: str
    slug: str
    description: str | None
    price: Decimal
    discounted_price: Decimal | None
    sku: str
    gender: Gender
    status: ProductStatus
    is_featured: bool
    is_new_arrival: bool
    is_top_selling: bool
    average_rating: Decimal
    total_reviews: int
    category: CategoryRead
    brand: BrandRead
    dress_style: DressStyleRead | None
    images: list[ProductImageRead]
    variants: list[VariantRead]
    created_at: datetime
    updated_at: datetime


class ProductSort(StrEnum):
    POPULAR = "popular"
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    RATING = "rating"


class ProductFilter(BaseModel):
    """Query-string filters for GET /products."""
    q: str | None = Field(default=None, max_length=100)
    category_id: int | None = None
    brand_id: int | None = None
    dress_style_id: int | None = None
    gender: Gender | None = None
    color_id: int | None = None
    size_id: int | None = None
    min_price: MoneyAmount | None = None
    max_price: MoneyAmount | None = None
    min_rating: float | None = Field(default=None, ge=0, le=5)
    in_stock: bool | None = None
    sort: ProductSort = ProductSort.POPULAR

    @model_validator(mode="after")
    def _price_range(self):
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price cannot exceed max_price")
        return self
