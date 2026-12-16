from sqlalchemy import Boolean, CheckConstraint, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin, fk_col


class Category(IdMixin, TimestampMixin, Base):
    __tablename__ = "categories"
    name: Mapped[str] = mapped_column(String(120), index=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(500))
    parent_id: Mapped[int | None] = fk_col("categories.id", ondelete="RESTRICT", nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    parent: Mapped["Category | None"] = relationship(back_populates="children", remote_side="Category.id")
    children: Mapped[list["Category"]] = relationship(back_populates="parent")


class Brand(IdMixin, TimestampMixin, Base):
    __tablename__ = "brands"
    name: Mapped[str] = mapped_column(String(120), unique=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    logo_url: Mapped[str | None] = mapped_column(String(500))
    storage_public_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class DressStyle(IdMixin, TimestampMixin, Base):
    """Casual, Formal, Party, Gym ... (homepage + product filter)."""
    __tablename__ = "dress_styles"
    name: Mapped[str] = mapped_column(String(80), unique=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    image_url: Mapped[str | None] = mapped_column(String(500))
    storage_public_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class ProductColor(IdMixin, TimestampMixin, Base):
    __tablename__ = "product_colors"
    __table_args__ = (CheckConstraint("hex_code ~ '^#[0-9A-Fa-f]{6}$'", name="hex_format"),)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    hex_code: Mapped[str] = mapped_column(String(7))


class ProductSize(IdMixin, TimestampMixin, Base):
    __tablename__ = "product_sizes"
    name: Mapped[str] = mapped_column(String(20), unique=True)  # XS, S, M, 32, ...
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
