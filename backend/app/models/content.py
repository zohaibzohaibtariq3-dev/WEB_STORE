from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.catalog import TimestampMixin

PAGE_TYPES = ("return_policy", "privacy_policy", "terms", "delivery_details", "support_info", "company_info",
              "banner", "other")


class Faq(TimestampMixin, Base):
    __tablename__ = "faqs"

    id: Mapped[int] = mapped_column(primary_key=True)
    question: Mapped[str] = mapped_column(String(300))
    answer: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(60), index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class WebsiteContent(TimestampMixin, Base):
    __tablename__ = "website_content"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    page_type: Mapped[str] = mapped_column(String(25), index=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str | None] = mapped_column(Text)            # plain text / Markdown — never rendered as raw HTML
    extra: Mapped[dict | None] = mapped_column(JSON)          # e.g. support email/phone/hours, banner CTA & discount
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
