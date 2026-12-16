from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.catalog import (Brand, Category, Product, ProductColor, ProductImage, ProductSize,
                                ProductVariant)
from app.repositories.catalog_repository import (AttributeRepository, BrandRepository, CategoryRepository,
                                                 ProductRepository)
from app.schemas.catalog import (BrandCreate, BrandUpdate, CategoryCreate, CategoryTree, CategoryUpdate,
                                 ColorCreate, ProductCreate, ProductUpdate, SizeCreate, VariantCreate,
                                 VariantUpdate)
from app.utils.slug import unique_slug
from app.services.storage import get_storage, safe_delete
from app.utils.storage import delete_image

MAX_IMAGES_PER_PRODUCT = 10

MAX_IMAGES_PER_PRODUCT = 10
MAX_IMAGE_BYTES = 5 * 1024 * 1024

def _store_image(file: UploadFile, folder: str):
    allowed_types = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }

    if file.content_type not in allowed_types:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Only JPEG, PNG or WebP images are allowed",
        )

    data = file.file.read(MAX_IMAGE_BYTES + 1)

    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            "Image exceeds 5 MB",
        )

    signatures = {
        ".jpg": data.startswith(b"\xff\xd8\xff"),
        ".png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        ".webp": data[:4] == b"RIFF" and data[8:12] == b"WEBP",
    }

    ext = allowed_types[file.content_type]

    if not signatures[ext]:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "File content is not a valid image",
        )

    return get_storage().save(data, folder, ext)


def _delete_stored_image(public_id: str | None, url: str | None = None):
    if public_id and public_id.startswith("afriva/"):
        safe_delete(public_id)
    elif url:
        delete_image(url)


def _commit(db: Session, message: str = "Duplicate or conflicting value"):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, message)


def _or_404(obj, what: str):
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{what} not found")
    return obj


# ---------------- Categories ----------------
def get_category(db: Session, category_id: int) -> Category:
    return _or_404(CategoryRepository.get(db, category_id), "Category")


def get_category_by_slug(db: Session, slug: str) -> Category:
    return _or_404(CategoryRepository.get_by_slug(db, slug), "Category")


def category_tree(db: Session) -> list[CategoryTree]:
    rows = CategoryRepository.all_active(db)
    nodes = {c.id: CategoryTree.model_validate(c) for c in rows}
    roots: list[CategoryTree] = []
    for c in rows:
        node = nodes[c.id]
        if c.parent_id in nodes:
            nodes[c.parent_id].children.append(node)
        elif c.parent_id is None:
            roots.append(node)
    return roots


def create_category(db: Session, data: CategoryCreate) -> Category:
    if data.parent_id is not None:
        get_category(db, data.parent_id)
    cat = Category(**data.model_dump(), slug=unique_slug(db, Category, data.name))
    db.add(cat)
    _commit(db)
    db.refresh(cat)
    return cat


def update_category(db: Session, category_id: int, data: CategoryUpdate) -> Category:
    cat = get_category(db, category_id)
    changes = data.model_dump(exclude_unset=True)
    if "parent_id" in changes and changes["parent_id"] is not None:
        new_parent = changes["parent_id"]
        get_category(db, new_parent)
        if new_parent in CategoryRepository.descendant_ids(db, cat.id):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "A category cannot be its own parent or descendant")
    if changes.get("name") and changes["name"] != cat.name:
        cat.slug = unique_slug(db, Category, changes["name"], exclude_id=cat.id)
    for k, v in changes.items():
        setattr(cat, k, v)
    _commit(db)
    db.refresh(cat)
    return cat


def delete_category(db: Session, category_id: int) -> None:
    cat = get_category(db, category_id)
    if CategoryRepository.has_children(db, cat.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Category has sub-categories; move or delete them first")
    if CategoryRepository.has_products(db, cat.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Category has products; move or delete them first")
    image = cat.image_url
    db.delete(cat)
    _commit(db)
    delete_image(image)


def set_category_image(db: Session, category_id: int, file: UploadFile) -> Category:
    cat = get_category(db, category_id)
    new_url = save_image(file, "categories")
    old, cat.image_url = cat.image_url, new_url
    _commit(db)
    delete_image(old)
    db.refresh(cat)
    return cat


# ---------------- Brands ----------------
def get_brand(db: Session, brand_id: int) -> Brand:
    return _or_404(BrandRepository.get(db, brand_id), "Brand")


def get_brand_by_slug(db: Session, slug: str) -> Brand:
    return _or_404(BrandRepository.get_by_slug(db, slug), "Brand")


def create_brand(db: Session, data: BrandCreate) -> Brand:
    if BrandRepository.get_by_name(db, data.name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Brand name already exists")
    brand = Brand(**data.model_dump(), slug=unique_slug(db, Brand, data.name))
    db.add(brand)
    _commit(db, "Brand name already exists")
    db.refresh(brand)
    return brand


def update_brand(db: Session, brand_id: int, data: BrandUpdate) -> Brand:
    brand = get_brand(db, brand_id)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name") and changes["name"].lower() != brand.name.lower():
        if BrandRepository.get_by_name(db, changes["name"]):
            raise HTTPException(status.HTTP_409_CONFLICT, "Brand name already exists")
        brand.slug = unique_slug(db, Brand, changes["name"], exclude_id=brand.id)
    for k, v in changes.items():
        setattr(brand, k, v)
    _commit(db, "Brand name already exists")
    db.refresh(brand)
    return brand


def delete_brand(db: Session, brand_id: int) -> None:
    brand = get_brand(db, brand_id)
    if BrandRepository.has_products(db, brand.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Brand has products; reassign or delete them first")
    logo = brand.logo_url
    db.delete(brand)
    _commit(db)
    delete_image(logo)


def set_brand_logo(db: Session, brand_id: int, file: UploadFile) -> Brand:
    brand = get_brand(db, brand_id)
    new_url = save_image(file, "brands")
    old, brand.logo_url = brand.logo_url, new_url
    _commit(db)
    delete_image(old)
    db.refresh(brand)
    return brand


# ---------------- Colors / sizes ----------------
def create_color(db: Session, data: ColorCreate) -> ProductColor:
    if db.scalar(select(ProductColor).where(func.lower(ProductColor.name) == data.name.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Color already exists")
    color = ProductColor(**data.model_dump())
    db.add(color)
    _commit(db, "Color already exists")
    db.refresh(color)
    return color


def create_size(db: Session, data: SizeCreate) -> ProductSize:
    if db.scalar(select(ProductSize).where(func.lower(ProductSize.name) == data.name.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Size already exists")
    size = ProductSize(**data.model_dump())
    db.add(size)
    _commit(db, "Size already exists")
    db.refresh(size)
    return size


# ---------------- Products ----------------
def get_product(db: Session, product_id: int, public: bool = True) -> Product:
    p = _or_404(ProductRepository.get(db, product_id), "Product")
    if public and p.status != "active":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return p


def get_product_by_slug(db: Session, slug: str) -> Product:
    p = _or_404(ProductRepository.get_by_slug(db, slug), "Product")
    if p.status != "active":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return p


def _sync_stock(product: Product) -> None:
    """When a product has variants, its stock is the sum of its variants."""
    if product.variants:
        product.stock_quantity = sum(v.stock_quantity for v in product.variants)


def _validate_refs(db: Session, category_id: int | None, brand_id: int | None) -> None:
    if category_id is not None and db.get(Category, category_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "category_id does not exist")
    if brand_id is not None and db.get(Brand, brand_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "brand_id does not exist")


def _check_variant_refs(db: Session, color_id: int, size_id: int) -> None:
    if db.get(ProductColor, color_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"color_id {color_id} does not exist")
    if db.get(ProductSize, size_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"size_id {size_id} does not exist")


def create_product(db: Session, data: ProductCreate) -> Product:
    _validate_refs(db, data.category_id, data.brand_id)
    if ProductRepository.sku_taken(db, data.sku):
        raise HTTPException(status.HTTP_409_CONFLICT, "SKU already exists")
    pairs = [(v.color_id, v.size_id) for v in data.variants]
    if len(pairs) != len(set(pairs)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Duplicate color/size variants in request")
    product = Product(**data.model_dump(exclude={"variants"}), slug=unique_slug(db, Product, data.name))
    for v in data.variants:
        _check_variant_refs(db, v.color_id, v.size_id)
        product.variants.append(ProductVariant(**v.model_dump()))
    _sync_stock(product)
    db.add(product)
    _commit(db, "SKU already exists")
    return ProductRepository.get(db, product.id)


def update_product(db: Session, product_id: int, data: ProductUpdate) -> Product:
    product = get_product(db, product_id, public=False)
    changes = data.model_dump(exclude_unset=True)
    _validate_refs(db, changes.get("category_id"), changes.get("brand_id"))
    if "sku" in changes and ProductRepository.sku_taken(db, changes["sku"], exclude_id=product.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "SKU already exists")
    if "slug" in changes and changes["slug"]:
        changes["slug"] = unique_slug(db, Product, changes["slug"], exclude_id=product.id)
    elif "slug" in changes:
        del changes["slug"]
    if "stock_quantity" in changes and product.variants:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "This product has variants; update stock on its variants instead")
    price = changes.get("price", product.price)
    discount = changes["discounted_price"] if "discounted_price" in changes else product.discounted_price
    if discount is not None and discount >= price:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "discounted_price must be lower than price")
    for k, v in changes.items():
        setattr(product, k, v)
    _commit(db, "SKU or slug already exists")
    return ProductRepository.get(db, product.id)


def delete_product(db: Session, product_id: int) -> None:
    product = get_product(db, product_id, public=False)
    urls = [img.url for img in product.images]
    db.delete(product)
    _commit(db)
    for u in urls:
        delete_image(u)


def add_images(db: Session, product_id: int, files: list[UploadFile], alt_text: str | None) -> Product:
    product = get_product(db, product_id, public=False)
    if len(product.images) + len(files) > MAX_IMAGES_PER_PRODUCT:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"A product can have at most {MAX_IMAGES_PER_PRODUCT} images")
    saved: list[str] = []
    try:
        for f in files:
            saved.append(save_image(f, "products"))
    except HTTPException:
        for u in saved:
            delete_image(u)
        raise
    next_order = max((i.sort_order for i in product.images), default=-1) + 1
    has_primary = any(i.is_primary for i in product.images)
    for n, url in enumerate(saved):
        product.images.append(ProductImage(url=url, alt_text=alt_text or product.name,
                                           is_primary=(not has_primary and n == 0), sort_order=next_order + n))
    _commit(db)
    return ProductRepository.get(db, product.id)


def remove_image(db: Session, product_id: int, image_id: int) -> Product:
    product = get_product(db, product_id, public=False)
    img = next((i for i in product.images if i.id == image_id), None)
    _or_404(img, "Image")
    was_primary, url = img.is_primary, img.url
    product.images.remove(img)
    db.flush()
    if was_primary and product.images:
        product.images[0].is_primary = True
    _commit(db)
    delete_image(url)
    return ProductRepository.get(db, product.id)


def set_primary_image(db: Session, product_id: int, image_id: int) -> Product:
    product = get_product(db, product_id, public=False)
    _or_404(next((i for i in product.images if i.id == image_id), None), "Image")
    for i in product.images:
        i.is_primary = i.id == image_id
    _commit(db)
    return ProductRepository.get(db, product.id)


def add_variant(db: Session, product_id: int, data: VariantCreate) -> Product:
    product = get_product(db, product_id, public=False)
    _check_variant_refs(db, data.color_id, data.size_id)
    if any(v.color_id == data.color_id and v.size_id == data.size_id for v in product.variants):
        raise HTTPException(status.HTTP_409_CONFLICT, "This color/size variant already exists")
    product.variants.append(ProductVariant(**data.model_dump()))
    db.flush()
    _sync_stock(product)
    _commit(db, "Variant SKU already exists")
    return ProductRepository.get(db, product.id)


def update_variant(db: Session, product_id: int, variant_id: int, data: VariantUpdate) -> Product:
    product = get_product(db, product_id, public=False)
    variant = _or_404(next((v for v in product.variants if v.id == variant_id), None), "Variant")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(variant, k, v)
    _sync_stock(product)
    _commit(db, "Variant SKU already exists")
    return ProductRepository.get(db, product.id)


def delete_variant(db: Session, product_id: int, variant_id: int) -> Product:
    product = get_product(db, product_id, public=False)
    variant = _or_404(next((v for v in product.variants if v.id == variant_id), None), "Variant")
    product.variants.remove(variant)
    db.flush()
    if product.variants:
        _sync_stock(product)
    else:
        product.stock_quantity = 0
    _commit(db)
    return ProductRepository.get(db, product.id)
