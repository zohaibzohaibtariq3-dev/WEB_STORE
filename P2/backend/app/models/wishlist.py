from datetime import datetime

from sqlalchemy import DateTime, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin, fk_col


class Wishlist(IdMixin, TimestampMixin, Base):
    __tablename__ = "wishlists"
    user_id: Mapped[int] = fk_col("users.id", ondelete="CASCADE", unique=True)
    items: Mapped[list["WishlistItem"]] = relationship(
        back_populates="wishlist", cascade="all, delete-orphan", passive_deletes=True)


class WishlistItem(IdMixin, Base):
    __tablename__ = "wishlist_items"
    __table_args__ = (UniqueConstraint("wishlist_id", "product_id", name="uq_wishlist_items_product"),)
    wishlist_id: Mapped[int] = fk_col("wishlists.id", ondelete="CASCADE")
    product_id: Mapped[int] = fk_col("products.id", ondelete="CASCADE")
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    wishlist: Mapped[Wishlist] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()  # noqa: F821
