from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin, enum_col, fk_col
from app.models.enums import ContentType


class FAQ(IdMixin, TimestampMixin, Base):
    __tablename__ = "faqs"
    question: Mapped[str] = mapped_column(String(300))
    answer: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(80), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class WebsiteContent(IdMixin, TimestampMixin, Base):
    """Policies, support/company info and homepage banners, all admin-managed."""
    __tablename__ = "website_content"
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    content_type: Mapped[ContentType] = mapped_column(enum_col(ContentType, "content_type"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str | None] = mapped_column(Text)
    extra: Mapped[dict | None] = mapped_column(JSONB)  # e.g. banner cta text / link / image
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_by_user_id: Mapped[int | None] = fk_col("users.id", ondelete="SET NULL", nullable=True)


class StoreSetting(TimestampMixin, Base):
    """Key/value business config, e.g. return_window_days, currency, default shipping."""
    __tablename__ = "store_settings"
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict] = mapped_column(JSONB)
    description: Mapped[str | None] = mapped_column(String(255))
