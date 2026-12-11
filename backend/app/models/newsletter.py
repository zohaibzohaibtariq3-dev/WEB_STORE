from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import IdMixin, enum_col, fk_col
from app.models.enums import SubscriptionStatus


class NewsletterSubscriber(IdMixin, Base):
    __tablename__ = "newsletter_subscribers"
    __table_args__ = (CheckConstraint("email = lower(email)", name="email_lowercase"),)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    status: Mapped[SubscriptionStatus] = mapped_column(
        enum_col(SubscriptionStatus, "subscription_status"), default=SubscriptionStatus.SUBSCRIBED, index=True)
    unsubscribe_token: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int | None] = fk_col("users.id", ondelete="SET NULL", nullable=True)
    subscribed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    unsubscribed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
