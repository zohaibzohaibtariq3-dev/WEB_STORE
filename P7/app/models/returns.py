
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import TimestampMixin
from app.models.order import Order, OrderItem
from app.models.payment import Refund


RETURN_REASONS = {
    "defective": "Item is defective or damaged",
    "wrong_item": "I received the wrong item",
    "not_as_described": "Item is not as described",
    "size_issue": "Size or fit problem",
    "changed_mind": "I changed my mind",
    "other": "Other",
}

ACTIVE_RETURN_STATUSES = ("requested", "approved", "received")


class ReturnRequest(TimestampMixin, Base):
    __tablename__ = "return_requests"

    id: Mapped[int] = mapped_column(primary_key=True)

    return_number: Mapped[str] = mapped_column(
        String(30), unique=True, index=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="RESTRICT"),
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(15), default="requested", index=True
    )

    reason: Mapped[str] = mapped_column(String(30))
    description: Mapped[str | None] = mapped_column(Text)
    admin_note: Mapped[str | None] = mapped_column(String(255))

    estimated_refund: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0")
    )

    refund_id: Mapped[int | None] = mapped_column(
        ForeignKey("refunds.id", ondelete="SET NULL")
    )

    order: Mapped[Order] = relationship()
    refund: Mapped[Refund | None] = relationship()

    items: Mapped[list["ReturnItem"]] = relationship(
        back_populates="return_request",
        cascade="all, delete-orphan",
        order_by="ReturnItem.id",
    )

    images: Mapped[list["ReturnImage"]] = relationship(
        back_populates="return_request",
        cascade="all, delete-orphan",
        order_by="ReturnImage.id",
    )

    @property
    def effective_status(self) -> str:
        """Return refunded when the linked refund is completed."""
        if (
            self.status == "received"
            and self.refund is not None
            and self.refund.status == "completed"
        ):
            return "refunded"

        return self.status

    @property
    def order_number(self) -> str:
        return self.order.order_number


class ReturnItem(Base):
    __tablename__ = "return_items"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_return_item_qty_positive",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    return_id: Mapped[int] = mapped_column(
        ForeignKey("return_requests.id", ondelete="CASCADE"),
        index=True,
    )

    order_item_id: Mapped[int] = mapped_column(
        ForeignKey("order_items.id", ondelete="RESTRICT"),
        index=True,
    )

    quantity: Mapped[int] = mapped_column(Integer)

    return_request: Mapped[ReturnRequest] = relationship(
        back_populates="items"
    )

    order_item: Mapped[OrderItem] = relationship()

    @property
    def product_name(self) -> str:
        return self.order_item.product_name

    @property
    def color(self) -> str | None:
        return self.order_item.color

    @property
    def size(self) -> str | None:
        return self.order_item.size

    @property
    def unit_price(self) -> Decimal:
        return self.order_item.unit_price


class ReturnImage(Base):
    __tablename__ = "return_images"

    id: Mapped[int] = mapped_column(primary_key=True)

    return_id: Mapped[int] = mapped_column(
        ForeignKey("return_requests.id", ondelete="CASCADE"),
        index=True,
    )

    url: Mapped[str] = mapped_column(String(500))

    storage_public_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    return_request: Mapped[ReturnRequest] = relationship(
        back_populates="images"
    )
