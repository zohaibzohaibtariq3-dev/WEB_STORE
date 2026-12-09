from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin, enum_col, fk_col
from app.models.enums import ReturnReason, ReturnStatus


class ReturnRequest(IdMixin, TimestampMixin, Base):
    __tablename__ = "return_requests"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)
    order_id: Mapped[int] = fk_col("orders.id", ondelete="CASCADE")
    order_item_id: Mapped[int] = fk_col("order_items.id", ondelete="CASCADE")
    user_id: Mapped[int] = fk_col("users.id", ondelete="CASCADE")
    quantity: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    reason: Mapped[ReturnReason] = mapped_column(enum_col(ReturnReason, "return_reason"))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ReturnStatus] = mapped_column(
        enum_col(ReturnStatus, "return_status"), default=ReturnStatus.REQUESTED, index=True)
    admin_note: Mapped[str | None] = mapped_column(Text)
    reviewed_by_user_id: Mapped[int | None] = fk_col("users.id", ondelete="SET NULL", nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    images: Mapped[list["ReturnRequestImage"]] = relationship(
        back_populates="return_request", cascade="all, delete-orphan", passive_deletes=True)


class ReturnRequestImage(IdMixin, Base):
    __tablename__ = "return_request_images"
    return_request_id: Mapped[int] = fk_col("return_requests.id", ondelete="CASCADE")
    url: Mapped[str] = mapped_column(String(500))
    storage_public_id: Mapped[str | None] = mapped_column(String(255))

    return_request: Mapped[ReturnRequest] = relationship(back_populates="images")
