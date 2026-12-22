from decimal import Decimal
from typing import Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

T = TypeVar("T")
Gender = Literal["men", "women", "kids", "unisex"]
ProductStatus = Literal["draft", "active", "archived"]
SortOption = Literal["popular", "newest", "price_asc", "price_desc", "rating"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


# ---------- Categories ----------
class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: Optional[str] = None
    parent_id: Optional[int] = None
    sort_order: int = 0
    is_active: bool = True

    model_config = ConfigDict(json_schema_extra={"example": {"name": "T-shirts", "parent_id": None, "sort_order": 1}})


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = None
    parent_id: Optional[int] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class CategoryOut(ORM):
    id: int
    name: str
    slug: str
    description: Optional[str]
    image_url: Optional[str]
    parent_id: Optional[int]
    sort_order: int
    is_active: bool


class CategoryTree(CategoryOut):
    children: list["CategoryTree"] = []


class CategoryBrief(ORM):
    id: int
    name: str
    slug: str


# ---------- Brands ----------
class BrandCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: Optional[str] = None
    is_featured: bool = False
    is_active: bool = True


class BrandUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = None
    is_featured: Optional[bool] = None
    is_active: Optional[bool] = None


class BrandOut(ORM):
    id: int
    name: str
    slug: str
    description: Optional[str]
    logo_url: Optional[str]
    is_featured: bool
    is_active: bool


class BrandBrief(ORM):
    id: int
    name: str
    slug: str
    logo_url: Optional[str]


# ---------- Colors / sizes / variants ----------
class ColorCreate(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    hex_code: Optional[str] = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")


class ColorOut(ORM):
    id: int
    name: str
    hex_code: Optional[str]


class SizeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    sort_order: int = 0


class SizeOut(ORM):
    id: int
    name: str
    sort_order: int


class VariantCreate(BaseModel):
    color_id: int
    size_id: int
    stock_quantity: int = Field(default=0, ge=0)
    sku: Optional[str] = Field(default=None, max_length=64)


class VariantUpdate(BaseModel):
    stock_quantity: Optional[int] = Field(default=None, ge=0)
    sku: Optional[str] = Field(default=None, max_length=64)


class VariantOut(ORM):
    id: int
    sku: Optional[str]
    stock_quantity: int
    color: ColorOut
    size: SizeOut


class ImageOut(ORM):
    id: int
    url: str
    alt_text: Optional[str]
    is_primary: bool
    sort_order: int


class ImageUpdate(BaseModel):
    alt_text: Optional[str] = Field(default=None, max_length=200)
    sort_order: Optional[int] = Field(default=None, ge=0)


# ---------- Products ----------
class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: Optional[str] = None
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    discounted_price: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    sku: str = Field(min_length=2, max_length=64)
    category_id: int
    brand_id: Optional[int] = None
    gender: Gender = "unisex"
    dress_style: Optional[str] = Field(default=None, max_length=50)
    stock_quantity: int = Field(default=0, ge=0)
    status: ProductStatus = "active"
    is_featured: bool = False
    is_new_arrival: bool = False
    is_top_selling: bool = False
    variants: list[VariantCreate] = []

    @model_validator(mode="after")
    def _discount_below_price(self):
        if self.discounted_price is not None and self.discounted_price >= self.price:
            raise ValueError("discounted_price must be lower than price")
        return self

    model_config = ConfigDict(json_schema_extra={"example": {
        "name": "Classic Cotton T-shirt", "description": "Soft 100% cotton tee", "price": "29.99",
        "discounted_price": "24.99", "sku": "TS-CLS-001", "category_id": 1, "brand_id": 1,
        "gender": "men", "dress_style": "Casual", "is_new_arrival": True,
        "variants": [{"color_id": 1, "size_id": 2, "stock_quantity": 25}]}})


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    slug: Optional[str] = Field(default=None, min_length=2, max_length=250)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    discounted_price: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    sku: Optional[str] = Field(default=None, min_length=2, max_length=64)
    category_id: Optional[int] = None
    brand_id: Optional[int] = None
    gender: Optional[Gender] = None
    dress_style: Optional[str] = Field(default=None, max_length=50)
    stock_quantity: Optional[int] = Field(default=None, ge=0)
    status: Optional[ProductStatus] = None
    is_featured: Optional[bool] = None
    is_new_arrival: Optional[bool] = None
    is_top_selling: Optional[bool] = None

    @field_validator("slug")
    @classmethod
    def _slug_chars(cls, v):
        import re
        if v and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", v):
            raise ValueError("slug may contain lowercase letters, digits and hyphens only")
        return v


class ProductListItem(ORM):
    id: int
    name: str
    slug: str
    price: Decimal
    discounted_price: Optional[Decimal]
    final_price: Decimal
    discount_percent: int
    primary_image_url: Optional[str]
    category_id: int
    category_name: Optional[str] = None
    brand_id: Optional[int]
    brand_name: Optional[str] = None
    gender: str
    dress_style: Optional[str]
    average_rating: Decimal
    total_reviews: int
    in_stock: bool
    is_featured: bool
    is_new_arrival: bool
    is_top_selling: bool
    colors: list[str]
    sizes: list[str]


class AdminProductListItem(ProductListItem):
    sku: str
    status: str
    stock_quantity: int
    description: Optional[str] = None


class ProductOut(ProductListItem):
    description: Optional[str]
    sku: str
    status: str
    stock_quantity: int
    sold_count: int
    category: CategoryBrief
    brand: Optional[BrandBrief]
    images: list[ImageOut]
    variants: list[VariantOut]


class DressStyleRead(ORM):
    id: int
    name: str
    slug: str


# Backwards-compatible aliases used by app.schemas.product
CategoryRead = CategoryOut
BrandRead = BrandOut
ColorRead = ColorOut
SizeRead = SizeOut
