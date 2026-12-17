import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.catalog import ORM
from app.schemas.shopping import IdType

EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
ReviewSort = Literal["latest", "oldest", "highest", "lowest"]


# ---------------- Reviews ----------------
class ReviewCreate(BaseModel):
    product_id: int
    rating: int = Field(ge=1, le=5)
    title: Optional[str] = Field(default=None, max_length=150)
    body: Optional[str] = Field(default=None, max_length=3000)

    model_config = ConfigDict(json_schema_extra={"example": {
        "product_id": 1, "rating": 5, "title": "Great fit", "body": "Fabric is soft and true to size."}})


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    title: Optional[str] = Field(default=None, max_length=150)
    body: Optional[str] = Field(default=None, max_length=3000)


class ReviewImageOut(ORM):
    id: int
    url: str


class ReviewOut(ORM):
    id: int
    product_id: int
    product_name: str
    product_slug: str
    rating: int
    title: Optional[str]
    body: Optional[str]
    reviewer_name: str
    is_verified_purchase: bool
    status: str
    moderation_note: Optional[str]
    images: list[ReviewImageOut]
    created_at: datetime
    updated_at: Optional[datetime]


class ReviewAdminOut(ReviewOut):
    user_id: IdType


class RatingSummary(BaseModel):
    product_id: int
    average_rating: Decimal
    total_reviews: int
    distribution: dict[str, int]


class ReviewEligibility(BaseModel):
    product_id: int
    can_review: bool
    has_reviewed: bool
    would_be_verified: bool
    reason: Optional[str]


class RejectReview(BaseModel):
    reason: str = Field(min_length=3, max_length=255)


# ---------------- Notifications ----------------
class NotificationOut(ORM):
    id: int
    type: str
    title: str
    message: str
    data: Optional[dict[str, Any]]
    is_read: bool
    created_at: datetime
    read_at: Optional[datetime]


class UnreadCount(BaseModel):
    unread: int


class NotificationSend(BaseModel):
    user_id: IdType
    title: str = Field(min_length=2, max_length=150)
    message: str = Field(min_length=2, max_length=500)
    type: Literal["system", "order", "payment", "delivery", "return"] = "system"


class ReminderResult(BaseModel):
    created: int


# ---------------- Newsletter ----------------
class SubscribeIn(BaseModel):
    email: str = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def _valid(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address")
        return v

    model_config = ConfigDict(json_schema_extra={"example": {"email": "customer@example.com"}})


class UnsubscribeIn(BaseModel):
    token: str = Field(min_length=16, max_length=64)


class SubscribeOut(BaseModel):
    status: Literal["subscribed", "already_subscribed", "resubscribed"]
    message: str


class SubscriberOut(ORM):
    id: int
    email: str
    status: str
    source: Optional[str]
    subscribed_at: datetime
    unsubscribed_at: Optional[datetime]


class SubscriberStats(BaseModel):
    active: int
    unsubscribed: int
    total: int
