import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.catalog import (Brand, Category, Product, ProductColor, ProductImage, ProductSize,
                                ProductVariant)

PRODUCT_LOAD = (
    selectinload(Product.images),
    selectinload(Product.variants).selectinload(ProductVariant.color),
    selectinload(Product.variants).selectinload(ProductVariant.size),
    selectinload(Product.category),
    selectinload(Product.brand),
)


def paginate_meta(total: int, page: int, page_size: int) -> dict:
    return {"total": total, "page": page, "page_size": page_size, "pages": math.ceil(total / page_size) if total else 0}


def _like(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class CategoryRepository:
    @staticmethod
    def get(db: Session, category_id: int) -> Optional[Category]:
        return db.get(Category, category_id)

    @staticmethod
    def get_by_slug(db: Session, slug: str) -> Optional[Category]:
        return db.scalar(select(Category).where(Category.slug == slug))

    @staticmethod
    def list_page(db: Session, q: str | None, parent_id: int | None, root_only: bool, only_active: bool,
             page: int, page_size: int):
        conds = []
        if only_active:
            conds.append(Category.is_active.is_(True))
        if q:
            conds.append(Category.name.ilike(_like(q), escape="\\"))
        if parent_id is not None:
            conds.append(Category.parent_id == parent_id)
        elif root_only:
            conds.append(Category.parent_id.is_(None))
        total = db.scalar(select(func.count(Category.id)).where(*conds)) or 0
        rows = db.scalars(select(Category).where(*conds).order_by(Category.sort_order, Category.name)
                          .offset((page - 1) * page_size).limit(page_size)).all()
        return rows, total

    @staticmethod
    def all_active(db: Session) -> list[Category]:
        return list(db.scalars(select(Category).where(Category.is_active.is_(True))
                               .order_by(Category.sort_order, Category.name)))

    @staticmethod
    def descendant_ids(db: Session, root_id: int) -> set[int]:
        ids, frontier = {root_id}, [root_id]
        while frontier:
            rows = db.scalars(select(Category.id).where(Category.parent_id.in_(frontier))).all()
            frontier = [r for r in rows if r not in ids]
            ids.update(frontier)
        return ids

    @staticmethod
    def has_children(db: Session, category_id: int) -> bool:
        return db.scalar(select(exists().where(Category.parent_id == category_id))) or False

    @staticmethod
    def has_products(db: Session, category_id: int) -> bool:
        return db.scalar(select(exists().where(Product.category_id == category_id))) or False


class BrandRepository:
    @staticmethod
    def get(db: Session, brand_id: int) -> Optional[Brand]:
        return db.get(Brand, brand_id)

    @staticmethod
    def get_by_slug(db: Session, slug: str) -> Optional[Brand]:
        return db.scalar(select(Brand).where(Brand.slug == slug))

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Brand]:
        return db.scalar(select(Brand).where(func.lower(Brand.name) == name.lower()))

    @staticmethod
    def list_page(db: Session, q: str | None, featured: bool | None, only_active: bool, page: int, page_size: int):
        conds = []
        if only_active:
            conds.append(Brand.is_active.is_(True))
        if q:
            conds.append(Brand.name.ilike(_like(q), escape="\\"))
        if featured is not None:
            conds.append(Brand.is_featured.is_(featured))
        total = db.scalar(select(func.count(Brand.id)).where(*conds)) or 0
        rows = db.scalars(select(Brand).where(*conds).order_by(Brand.name)
                          .offset((page - 1) * page_size).limit(page_size)).all()
        return rows, total

    @staticmethod
    def has_products(db: Session, brand_id: int) -> bool:
        return db.scalar(select(exists().where(Product.brand_id == brand_id))) or False


@dataclass
class ProductFilters:
    q: str | None = None
    category_id: int | None = None
    category_slug: str | None = None
    brand_id: int | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    color: str | None = None
    size: str | None = None
    dress_style: str | None = None
    gender: str | None = None
    in_stock: bool | None = None
    min_rating: float | None = None
    status: str | None = None  # admin listing only
    sort: str = "newest"


class ProductRepository:
    @staticmethod
    def get(db: Session, product_id: int) -> Optional[Product]:
        return db.scalar(select(Product).where(Product.id == product_id).options(*PRODUCT_LOAD))

    @staticmethod
    def get_by_slug(db: Session, slug: str) -> Optional[Product]:
        return db.scalar(select(Product).where(Product.slug == slug).options(*PRODUCT_LOAD))

    @staticmethod
    def sku_taken(db: Session, sku: str, exclude_id: int | None = None) -> bool:
        stmt = select(Product.id).where(func.lower(Product.sku) == sku.lower())
        if exclude_id is not None:
            stmt = stmt.where(Product.id != exclude_id)
        return db.scalar(stmt) is not None

    @staticmethod
    def list_page(db: Session, f: ProductFilters, page: int, page_size: int, public: bool = True):
        eff_price = func.coalesce(Product.discounted_price, Product.price)
        conds = []
        if public:
            conds.append(Product.status == "active")
        elif f.status:
            conds.append(Product.status == f.status)

        if f.q:
            like = _like(f.q)
            conds.append(or_(Product.name.ilike(like, escape="\\"), Product.description.ilike(like, escape="\\"),
                             Product.sku.ilike(like, escape="\\")))
        cat_id = f.category_id
        if cat_id is None and f.category_slug:
            cat = CategoryRepository.get_by_slug(db, f.category_slug)
            cat_id = cat.id if cat else -1
        if cat_id is not None:
            conds.append(Product.category_id.in_(CategoryRepository.descendant_ids(db, cat_id)))
        if f.brand_id is not None:
            conds.append(Product.brand_id == f.brand_id)
        if f.min_price is not None:
            conds.append(eff_price >= f.min_price)
        if f.max_price is not None:
            conds.append(eff_price <= f.max_price)
        if f.dress_style:
            conds.append(func.lower(Product.dress_style) == f.dress_style.lower())
        if f.gender:
            conds.append(Product.gender == f.gender)
        if f.in_stock is True:
            conds.append(Product.stock_quantity > 0)
        elif f.in_stock is False:
            conds.append(Product.stock_quantity == 0)
        if f.min_rating is not None:
            conds.append(Product.average_rating >= f.min_rating)
        if f.color or f.size:
            sub = (select(ProductVariant.id)
                   .join(ProductColor, ProductColor.id == ProductVariant.color_id)
                   .join(ProductSize, ProductSize.id == ProductVariant.size_id)
                   .where(ProductVariant.product_id == Product.id, ProductVariant.stock_quantity > 0))
            if f.color:
                sub = sub.where(func.lower(ProductColor.name) == f.color.lower())
            if f.size:
                sub = sub.where(func.lower(ProductSize.name) == f.size.lower())
            conds.append(exists(sub))

        order = {
            "popular": (Product.sold_count.desc(), Product.id.desc()),
            "newest": (Product.created_at.desc(), Product.id.desc()),
            "price_asc": (eff_price.asc(), Product.id.asc()),
            "price_desc": (eff_price.desc(), Product.id.desc()),
            "rating": (Product.average_rating.desc(), Product.total_reviews.desc(), Product.id.desc()),
        }[f.sort]

        total = db.scalar(select(func.count(Product.id)).where(*conds)) or 0
        rows = db.scalars(select(Product).where(*conds).order_by(*order)
                          .offset((page - 1) * page_size).limit(page_size).options(*PRODUCT_LOAD)).all()
        return rows, total

    @staticmethod
    def _active(db: Session, *order, where=None, limit: int = 8):
        stmt = select(Product).where(Product.status == "active")
        if where is not None:
            stmt = stmt.where(where)
        return list(db.scalars(stmt.order_by(*order).limit(limit).options(*PRODUCT_LOAD)))

    @classmethod
    def new_arrivals(cls, db, limit):
        return cls._active(db, Product.created_at.desc(), Product.id.desc(), where=Product.is_new_arrival.is_(True), limit=limit)

    @classmethod
    def top_sellers(cls, db, limit):
        return cls._active(db, Product.is_top_selling.desc(), Product.sold_count.desc(), Product.id.desc(),
                           where=or_(Product.is_top_selling.is_(True), Product.sold_count > 0), limit=limit)

    @classmethod
    def featured(cls, db, limit):
        return cls._active(db, Product.created_at.desc(), Product.id.desc(), where=Product.is_featured.is_(True), limit=limit)

    @classmethod
    def related(cls, db, product: Product, limit):
        return cls._active(db, Product.sold_count.desc(), Product.id.desc(),
                           where=(Product.category_id == product.category_id) & (Product.id != product.id), limit=limit)

    @staticmethod
    def dress_styles(db: Session) -> list[str]:
        rows = db.scalars(select(Product.dress_style).where(Product.status == "active", Product.dress_style.is_not(None))
                          .distinct().order_by(Product.dress_style))
        return list(rows)


class AttributeRepository:
    @staticmethod
    def colors(db: Session): return list(db.scalars(select(ProductColor).order_by(ProductColor.name)))

    @staticmethod
    def sizes(db: Session): return list(db.scalars(select(ProductSize).order_by(ProductSize.sort_order, ProductSize.name)))
