from sqlalchemy import Boolean, CheckConstraint, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin, enum_col, fk_col
from app.models.enums import ReviewStatus
from sqlalchemy import Integer


class Review(IdMixin, TimestampMixin, Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("product_id", "user_id", name="uq_reviews_product_user"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
    )
    product_id: Mapped[int] = fk_col("products.id", ondelete="CASCADE", index=True)
    user_id: Mapped[int] = fk_col("users.id", ondelete="CASCADE")
    order_item_id: Mapped[int | None] = fk_col("order_items.id", ondelete="SET NULL", nullable=True)
    rating: Mapped[int] = mapped_column(Integer)
    title: Mapped[str | None] = mapped_column(String(150))
    body: Mapped[str | None] = mapped_column(Text)
    is_verified_purchase: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    status: Mapped[ReviewStatus] = mapped_column(
        enum_col(ReviewStatus, "review_status"), default=ReviewStatus.PENDING, index=True)
    moderation_note: Mapped[str | None] = mapped_column(String(500))

    images: Mapped[list["ReviewImage"]] = relationship(
        back_populates="review", cascade="all, delete-orphan", passive_deletes=True)
    user: Mapped["User"] = relationship()  # noqa: F821


class ReviewImage(IdMixin, Base):
    __tablename__ = "review_images"
    review_id: Mapped[int] = fk_col("reviews.id", ondelete="CASCADE")
    url: Mapped[str] = mapped_column(String(500))
    storage_public_id: Mapped[str | None] = mapped_column(String(255))

    review: Mapped[Review] = relationship(back_populates="images")
