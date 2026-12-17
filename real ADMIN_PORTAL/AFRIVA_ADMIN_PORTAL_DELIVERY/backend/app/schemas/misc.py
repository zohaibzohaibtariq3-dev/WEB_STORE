"""Notifications, newsletter, FAQ and website content."""
from datetime import datetime

from pydantic import EmailStr, Field, field_validator

from app.models.enums import ContentType, NotificationType, SubscriptionStatus
from app.schemas.base import ORMModel, Slug, StrictRequest


class NotificationRead(ORMModel):
    id: int
    type: NotificationType
    title: str
    message: str
    data: dict | None
    is_read: bool
    created_at: datetime


class UnreadCount(ORMModel):
    unread_count: int


class NewsletterSubscribe(StrictRequest):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _lower(cls, v: str) -> str:
        return v.lower()


class NewsletterRead(ORMModel):
    id: int
    email: EmailStr
    status: SubscriptionStatus
    subscribed_at: datetime
    unsubscribed_at: datetime | None


class FAQCreate(StrictRequest):
    question: str = Field(min_length=3, max_length=300)
    answer: str = Field(min_length=1)
    category: str | None = Field(default=None, max_length=80)
    sort_order: int = 0
    is_published: bool = True


class FAQUpdate(StrictRequest):
    question: str | None = Field(default=None, min_length=3, max_length=300)
    answer: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, max_length=80)
    sort_order: int | None = None
    is_published: bool | None = None


class FAQRead(ORMModel):
    id: int
    question: str
    answer: str
    category: str | None
    sort_order: int
    is_published: bool


class ContentCreate(StrictRequest):
    slug: Slug
    content_type: ContentType
    title: str = Field(min_length=1, max_length=200)
    body: str | None = None
    extra: dict | None = None
    is_published: bool = False


class ContentUpdate(StrictRequest):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = None
    extra: dict | None = None
    is_published: bool | None = None


class ContentRead(ORMModel):
    id: int
    slug: str
    content_type: ContentType
    title: str
    body: str | None
    extra: dict | None
    is_published: bool
    published_at: datetime | None
    updated_at: datetime
