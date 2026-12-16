
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class Category(TimestampMixin, Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    slug: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)

    image_url: Mapped[str | None] = mapped_column(String(500))
    image_public_id: Mapped[str | None] = mapped_column(String(255))

    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        index=True,
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    parent: Mapped["Category | None"] = relationship(
        remote_side="Category.id",
        back_populates="children",
    )
    children: Mapped[list["Category"]] = relationship(
        back_populates="parent",
    )


class Brand(TimestampMixin, Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)

    logo_url: Mapped[str | None] = mapped_column(String(500))
    logo_public_id: Mapped[str | None] = mapped_column(String(255))

    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ProductColor(Base):
    __tablename__ = "product_colors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    hex_code: Mapped[str | None] = mapped_column(String(7))


class ProductSize(Base):
    __tablename__ = "product_sizes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Product(TimestampMixin, Base):
    __tablename__ = "products"

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price_nonneg"),
        CheckConstraint(
            "discounted_price IS NULL OR "
            "(discounted_price >= 0 AND discounted_price < price)",
            name="ck_products_discount_valid",
        ),
        CheckConstraint(
            "stock_quantity >= 0",
            name="ck_products_stock_nonneg",
        ),
        Index("ix_products_status_created", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    slug: Mapped[str] = mapped_column(String(250), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    discounted_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    sku: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        index=True,
    )
    brand_id: Mapped[int | None] = mapped_column(
        ForeignKey("brands.id", ondelete="RESTRICT"),
        index=True,
    )

    gender: Mapped[str] = mapped_column(String(20), default="unisex", index=True)
    dress_style: Mapped[str | None] = mapped_column(String(50), index=True)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)

    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_new_arrival: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_top_selling: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    average_rating: Mapped[Decimal] = mapped_column(
        Numeric(3, 2),
        default=Decimal("0"),
    )
    total_reviews: Mapped[int] = mapped_column(Integer, default=0)
    sold_count: Mapped[int] = mapped_column(Integer, default=0)

    category: Mapped[Category] = relationship()
    brand: Mapped[Brand | None] = relationship()

    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.sort_order, ProductImage.id",
    )

    variants: Mapped[list["ProductVariant"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )

    @property
    def final_price(self) -> Decimal:
        return (
            self.discounted_price
            if self.discounted_price is not None
            else self.price
        )

    @property
    def discount_percent(self) -> int:
        if self.discounted_price is None or not self.price:
            return 0

        return int(
            (
                (self.price - self.discounted_price)
                / self.price
                * 100
            ).quantize(Decimal("1"))
        )

    @property
    def in_stock(self) -> bool:
        return (self.stock_quantity or 0) > 0

    @property
    def primary_image_url(self) -> str | None:
        for img in self.images:
            if img.is_primary:
                return img.url

        return self.images[0].url if self.images else None

    @property
    def colors(self) -> list[str]:
        return sorted({v.color.name for v in self.variants})

    @property
    def sizes(self) -> list[str]:
        seen = {
            v.size.name: v.size.sort_order
            for v in self.variants
        }
        return sorted(seen, key=lambda n: (seen[n], n))


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(primary_key=True)

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        index=True,
    )

    url: Mapped[str] = mapped_column("image_url", String(500))
    public_id: Mapped[str | None] = mapped_column(
        "public_id",
        String(255),
    )

    alt_text: Mapped[str | None] = mapped_column(String(200))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    product: Mapped[Product] = relationship(
        back_populates="images",
    )


class ProductVariant(Base):
    __tablename__ = "product_variants"

    __table_args__ = (
        UniqueConstraint(
            "product_id",
            "color_id",
            "size_id",
            name="uq_variant_product_color_size",
        ),
        CheckConstraint(
            "stock_quantity >= 0",
            name="ck_variant_stock_nonneg",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        index=True,
    )
    color_id: Mapped[int] = mapped_column(
        ForeignKey("product_colors.id", ondelete="RESTRICT"),
        index=True,
    )
    size_id: Mapped[int] = mapped_column(
        ForeignKey("product_sizes.id", ondelete="RESTRICT"),
        index=True,
    )

    sku: Mapped[str | None] = mapped_column(String(64), unique=True)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0)

    product: Mapped[Product] = relationship(
        back_populates="variants",
    )
    color: Mapped[ProductColor] = relationship()
    size: Mapped[ProductSize] = relationship()
