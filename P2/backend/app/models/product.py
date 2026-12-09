from decimal import Decimal

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, ForeignKey, Index, Integer,
                        Numeric, String, Text, UniqueConstraint, text)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, Money, TimestampMixin, enum_col, fk_col
from app.models.enums import Gender, ProductStatus


class Product(IdMixin, TimestampMixin, Base):
    """Stock lives on ProductVariant (color x size); a product needs >= 1 variant to be sellable."""
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price_non_negative"),
        CheckConstraint("discounted_price IS NULL OR (discounted_price >= 0 AND discounted_price <= price)",
                        name="discount_le_price"),
        CheckConstraint("average_rating >= 0 AND average_rating <= 5", name="rating_range"),
        CheckConstraint("total_reviews >= 0 AND sold_count >= 0", name="counters_non_negative"),
        Index("ix_products_search", text("to_tsvector('simple'::regconfig, (name::text || ' '::text) || COALESCE(description, ''::text))"),
              postgresql_using="gin"),
        Index("ix_products_listing", "status", "created_at"),
    )
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(220), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Money)
    discounted_price: Mapped[Decimal | None] = mapped_column(Money)
    sku: Mapped[str] = mapped_column(String(64), unique=True)
    category_id: Mapped[int] = fk_col("categories.id", ondelete="RESTRICT")
    brand_id: Mapped[int] = fk_col("brands.id", ondelete="RESTRICT")
    dress_style_id: Mapped[int | None] = fk_col("dress_styles.id", ondelete="SET NULL", nullable=True)
    gender: Mapped[Gender] = mapped_column(enum_col(Gender, "gender"), default=Gender.UNISEX)
    status: Mapped[ProductStatus] = mapped_column(
        enum_col(ProductStatus, "product_status"), default=ProductStatus.DRAFT, index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", index=True)
    is_new_arrival: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", index=True)
    is_top_selling: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", index=True)
    average_rating: Mapped[Decimal] = mapped_column(Numeric(3, 2), default=0, server_default="0")
    total_reviews: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    sold_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # "most popular" sort

    category: Mapped["Category"] = relationship()  # noqa: F821
    brand: Mapped["Brand"] = relationship()  # noqa: F821
    dress_style: Mapped["DressStyle | None"] = relationship()  # noqa: F821
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True,
        order_by="ProductImage.sort_order")
    variants: Mapped[list["ProductVariant"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True)


class ProductImage(IdMixin, TimestampMixin, Base):
    __tablename__ = "product_images"
    __table_args__ = (
        Index("uq_product_images_one_primary", "product_id", unique=True,
              postgresql_where=text("is_primary")),
    )
    product_id: Mapped[int] = fk_col("products.id", ondelete="CASCADE")
    url: Mapped[str] = mapped_column(String(500))
    storage_public_id: Mapped[str | None] = mapped_column(String(255))  # Cloudinary public_id
    alt_text: Mapped[str | None] = mapped_column(String(200))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    product: Mapped[Product] = relationship(back_populates="images")


class ProductVariant(IdMixin, TimestampMixin, Base):
    __tablename__ = "product_variants"
    __table_args__ = (
        UniqueConstraint("product_id", "color_id", "size_id", name="uq_product_variants_combo"),
        CheckConstraint("stock_quantity >= 0", name="stock_non_negative"),
        CheckConstraint("price_override IS NULL OR price_override >= 0", name="override_non_negative"),
    )
    product_id: Mapped[int] = fk_col("products.id", ondelete="CASCADE")
    color_id: Mapped[int] = fk_col("product_colors.id", ondelete="RESTRICT")
    size_id: Mapped[int] = fk_col("product_sizes.id", ondelete="RESTRICT")
    sku: Mapped[str] = mapped_column(String(80), unique=True)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    price_override: Mapped[Decimal | None] = mapped_column(Money)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    product: Mapped[Product] = relationship(back_populates="variants")
    color: Mapped["ProductColor"] = relationship()  # noqa: F821
    size: Mapped["ProductSize"] = relationship()  # noqa: F821
