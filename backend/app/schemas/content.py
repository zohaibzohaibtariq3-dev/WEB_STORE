import re
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.catalog import ORM, BrandOut, CategoryOut, ProductListItem
from app.schemas.engagement import ReviewOut

PageType = Literal["return_policy", "privacy_policy", "terms", "delivery_details", "support_info", "company_info",
                   "banner", "other"]
_UNSAFE = re.compile(r"<\s*script|javascript\s*:|\bon\w+\s*=", re.IGNORECASE)


def _safe(v: Optional[str]) -> Optional[str]:
    if v and _UNSAFE.search(v):
        raise ValueError("Script content is not allowed. Use plain text or Markdown.")
    return v


# ---------------- FAQ ----------------
class FaqCreate(BaseModel):
    question: str = Field(min_length=5, max_length=300)
    answer: str = Field(min_length=2, max_length=5000)
    category: Optional[str] = Field(default=None, max_length=60)
    sort_order: int = 0
    is_published: bool = True

    _v = field_validator("question", "answer")(lambda cls, v: _safe(v))


class FaqUpdate(BaseModel):
    question: Optional[str] = Field(default=None, min_length=5, max_length=300)
    answer: Optional[str] = Field(default=None, min_length=2, max_length=5000)
    category: Optional[str] = Field(default=None, max_length=60)
    sort_order: Optional[int] = None
    is_published: Optional[bool] = None

    _v = field_validator("question", "answer")(lambda cls, v: _safe(v))


class FaqOut(ORM):
    id: int
    question: str
    answer: str
    category: Optional[str]
    sort_order: int
    is_published: bool


# ---------------- Pages ----------------
class PageCreate(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", min_length=2, max_length=80)
    page_type: PageType
    title: str = Field(min_length=2, max_length=200)
    body: Optional[str] = Field(default=None, max_length=100000)
    extra: Optional[dict[str, Any]] = None
    is_published: bool = False

    _v = field_validator("title", "body")(lambda cls, v: _safe(v))

    model_config = ConfigDict(json_schema_extra={"example": {
        "slug": "privacy-policy", "page_type": "privacy_policy", "title": "Privacy Policy",
        "body": "We respect your privacy...", "is_published": True}})


class PageUpdate(BaseModel):
    page_type: Optional[PageType] = None
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    body: Optional[str] = Field(default=None, max_length=100000)
    extra: Optional[dict[str, Any]] = None
    is_published: Optional[bool] = None

    _v = field_validator("title", "body")(lambda cls, v: _safe(v))


class PageOut(ORM):
    slug: str
    page_type: str
    title: str
    body: Optional[str]
    extra: Optional[dict[str, Any]]
    is_published: bool
    published_at: Optional[datetime]
    updated_at: Optional[datetime]


class PageSummary(ORM):
    slug: str
    page_type: str
    title: str
    is_published: bool
    updated_at: Optional[datetime]


# ---------------- Homepage ----------------
class HomeStats(BaseModel):
    customers: int
    products: int
    brands: int
    reviews: int


class HomeOut(BaseModel):
    banner: Optional[PageOut]
    new_arrivals: list[ProductListItem]
    top_sellers: list[ProductListItem]
    featured_products: list[ProductListItem]
    featured_brands: list[BrandOut]
    categories: list[CategoryOut]
    dress_styles: list[str]
    stats: HomeStats
    reviews: list[ReviewOut]
