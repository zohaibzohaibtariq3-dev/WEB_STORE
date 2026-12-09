
"""Public catalog endpoints and admin-only catalog management."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.catalog import Brand, Category, Product
from app.models.auth import User
from app.schemas.catalog import (
    BrandCreate, BrandResponse, BrandUpdate,
    CategoryCreate, CategoryResponse, CategoryUpdate,
    ProductCreate, ProductResponse, ProductUpdate,
)

router = APIRouter(tags=["Catalog"])


def require_admin(user: User = Depends(get_current_user)) -> User:
    role_name = (user.role.name if user.role else "").lower()

    if role_name not in {"admin", "super_admin"}:
        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return user


# ---------------- CATEGORIES ----------------

@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    stmt = (
        select(Category)
        .where(Category.is_active.is_(True))
        .order_by(Category.sort_order, Category.name)
    )
    return db.scalars(stmt).all()


@router.post("/admin/categories", response_model=CategoryResponse, status_code=201)
def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    values = data.model_dump()
    values["slug"] = (
        values["slug"]
        or values["name"].strip().lower().replace(" ", "-")
    )

    if db.scalar(select(Category).where(Category.slug == values["slug"])):
        raise HTTPException(409, "Category slug already exists")

    if values["parent_id"] and not db.get(Category, values["parent_id"]):
        raise HTTPException(404, "Parent category not found")

    obj = Category(**values)
    db.add(obj)
    db.commit()
    db.refresh(obj)

    return obj


@router.patch("/admin/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    obj = db.get(Category, category_id)

    if not obj:
        raise HTTPException(404, "Category not found")

    values = data.model_dump(exclude_unset=True)

    if (
        "slug" in values
        and values["slug"] != obj.slug
        and db.scalar(
            select(Category).where(Category.slug == values["slug"])
        )
    ):
        raise HTTPException(409, "Category slug already exists")

    for key, value in values.items():
        setattr(obj, key, value)

    db.commit()
    db.refresh(obj)

    return obj


# ---------------- BRANDS ----------------

@router.get("/brands", response_model=list[BrandResponse])
def list_brands(db: Session = Depends(get_db)):
    stmt = (
        select(Brand)
        .where(Brand.is_active.is_(True))
        .order_by(Brand.name)
    )
    return db.scalars(stmt).all()


@router.post("/admin/brands", response_model=BrandResponse, status_code=201)
def create_brand(
    data: BrandCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    values = data.model_dump()
    values["slug"] = (
        values["slug"]
        or values["name"].strip().lower().replace(" ", "-")
    )

    exists = db.scalar(
        select(Brand).where(
            or_(
                Brand.slug == values["slug"],
                Brand.name == values["name"]
            )
        )
    )

    if exists:
        raise HTTPException(409, "Brand name or slug already exists")

    obj = Brand(**values)
    db.add(obj)
    db.commit()
    db.refresh(obj)

    return obj


@router.patch("/admin/brands/{brand_id}", response_model=BrandResponse)
def update_brand(
    brand_id: int,
    data: BrandUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    obj = db.get(Brand, brand_id)

    if not obj:
        raise HTTPException(404, "Brand not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(obj, key, value)

    db.commit()
    db.refresh(obj)

    return obj


# ---------------- PRODUCTS ----------------

@router.get("/products", response_model=list[ProductResponse])
def list_products(
    search: str | None = None,
    category_id: int | None = None,
    brand_id: int | None = None,
    featured: bool | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.brand),
            selectinload(Product.images),
            selectinload(Product.variants),
        )
        .where(Product.status == "active")
    )

    if search:
        stmt = stmt.where(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%"),
                Product.sku.ilike(f"%{search}%"),
            )
        )

    if category_id:
        stmt = stmt.where(Product.category_id == category_id)

    if brand_id:
        stmt = stmt.where(Product.brand_id == brand_id)

    if featured is not None:
        stmt = stmt.where(Product.is_featured.is_(featured))

    stmt = (
        stmt.order_by(Product.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    )

    return db.scalars(stmt).all()


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    stmt = (
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.brand),
            selectinload(Product.images),
            selectinload(Product.variants),
        )
        .where(
            Product.id == product_id,
            Product.status == "active",
        )
    )

    obj = db.scalar(stmt)

    if not obj:
        raise HTTPException(404, "Product not found")

    return obj


@router.post("/admin/products", response_model=ProductResponse, status_code=201)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    values = data.model_dump(exclude={"variants"})

    values["slug"] = (
        values["slug"]
        or values["name"].strip().lower().replace(" ", "-")
    )

    if not db.get(Category, values["category_id"]):
        raise HTTPException(404, "Category not found")

    if values.get("brand_id") and not db.get(Brand, values["brand_id"]):
        raise HTTPException(404, "Brand not found")

    duplicate = db.scalar(
        select(Product).where(
            or_(
                Product.slug == values["slug"],
                Product.sku == values["sku"],
            )
        )
    )

    if duplicate:
        raise HTTPException(409, "Product slug or SKU already exists")

    obj = Product(**values)
    db.add(obj)
    db.flush()

    from app.models.catalog import ProductVariant

    for variant in data.variants:
        db.add(
            ProductVariant(
                product_id=obj.id,
                **variant.model_dump()
            )
        )

    db.commit()

    return get_product(obj.id, db)


@router.patch("/admin/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    obj = db.get(Product, product_id)

    if not obj:
        raise HTTPException(404, "Product not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(obj, key, value)

    db.commit()

    return get_product(product_id, db)


@router.delete("/admin/products/{product_id}", status_code=204)
def archive_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    obj = db.get(Product, product_id)

    if not obj:
        raise HTTPException(404, "Product not found")

    obj.status = "archived"
    db.commit()

    return None
