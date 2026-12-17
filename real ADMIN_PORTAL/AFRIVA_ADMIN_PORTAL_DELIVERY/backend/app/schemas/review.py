from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from app.models.enums import ReviewStatus
from app.schemas.base import ORMModel, StrictRequest


class ReviewCreate(StrictRequest):
    product_id: int = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    title: str | None = Field(default=None, max_length=150)
    body: str | None = Field(default=None, max_length=3000)


class ReviewUpdate(StrictRequest):
    rating: int | None = Field(default=None, ge=1, le=5)
    title: str | None = Field(default=None, max_length=150)
    body: str | None = Field(default=None, max_length=3000)


class ReviewImageRead(ORMModel):
    id: int
    url: str


class ReviewRead(ORMModel):
    id: int
    product_id: int
    rating: int
    title: str | None
    body: str | None
    is_verified_purchase: bool
    status: ReviewStatus
    author_name: str | None = None
    created_at: datetime
    images: list[ReviewImageRead] = []


class ReviewSort(StrEnum):
    LATEST = "latest"
    HIGHEST = "highest"
    LOWEST = "lowest"


class ReviewFilter(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    sort: ReviewSort = ReviewSort.LATEST


class ReviewModeration(StrictRequest):
    status: ReviewStatus
    note: str | None = Field(default=None, max_length=500)


class RatingSummary(BaseModel):
    average_rating: float
    total_reviews: int
    distribution: dict[int, int]  # {5: n, 4: n, ...}
