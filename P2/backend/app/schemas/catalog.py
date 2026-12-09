from datetime import datetime

from pydantic import Field

from app.schemas.base import ORMModel, Slug, StrictRequest


class CategoryCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=120)
    slug: Slug | None = None  # generated from name when omitted
    description: str | None = None
    parent_id: int | None = Field(default=None, gt=0)
    sort_order: int = 0
    is_active: bool = True


class CategoryUpdate(StrictRequest):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: Slug | None = None
    description: str | None = None
    parent_id: int | None = Field(default=None, gt=0)
    sort_order: int | None = None
    is_active: bool | None = None


class CategoryRead(ORMModel):
    id: int
    name: str
    slug: str
    description: str | None
    image_url: str | None
    parent_id: int | None
    sort_order: int
    is_active: bool


class CategoryTree(CategoryRead):
    children: list["CategoryTree"] = []


class BrandCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=120)
    slug: Slug | None = None
    description: str | None = None
    is_featured: bool = False
    is_active: bool = True


class BrandUpdate(StrictRequest):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: Slug | None = None
    description: str | None = None
    is_featured: bool | None = None
    is_active: bool | None = None


class BrandRead(ORMModel):
    id: int
    name: str
    slug: str
    description: str | None
    logo_url: str | None
    is_featured: bool
    is_active: bool


class DressStyleCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=80)
    slug: Slug | None = None
    sort_order: int = 0
    is_active: bool = True


class DressStyleRead(ORMModel):
    id: int
    name: str
    slug: str
    image_url: str | None
    sort_order: int
    is_active: bool


class ColorCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=50)
    hex_code: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")


class ColorRead(ORMModel):
    id: int
    name: str
    hex_code: str


class SizeCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=20)
    sort_order: int = 0


class SizeRead(ORMModel):
    id: int
    name: str
    sort_order: int
