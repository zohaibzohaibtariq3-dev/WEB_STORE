from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin
from app.repositories.catalog_repository import (AttributeRepository, ProductFilters, ProductRepository,
                                                 paginate_meta)
from app.schemas.catalog import (AdminProductListItem, ColorCreate, ColorOut, ImageUpdate, Page,
                                 ProductCreate, ProductListItem, ProductOut, ProductStatus, ProductUpdate,
                                 SizeCreate, SizeOut, SortOption, VariantCreate, VariantUpdate, Gender)
from app.services import catalog_service as svc

router = APIRouter(prefix="/products", tags=["Products"])


def product_filters(
    q: Optional[str] = Query(None, description="Search name, description or SKU"),
    category_id: Optional[int] = Query(None, description="Includes sub-categories"),
    category_slug: Optional[str] = None,
    brand_id: Optional[int] = None,
    min_price: Optional[Decimal] = Query(None, ge=0),
    max_price: Optional[Decimal] = Query(None, ge=0),
    color: Optional[str] = None,
    size: Optional[str] = None,
    dress_style: Optional[str] = None,
    gender: Optional[Gender] = None,
    in_stock: Optional[bool] = Query(None, description="true = available, false = out of stock"),
    min_rating: Optional[float] = Query(None, ge=0, le=5),
    sort: SortOption = "newest",
) -> ProductFilters:
    return ProductFilters(q=q, category_id=category_id, category_slug=category_slug, brand_id=brand_id,
                          min_price=min_price, max_price=max_price, color=color, size=size,
                          dress_style=dress_style, gender=gender, in_stock=in_stock, min_rating=min_rating,
                          sort=sort)


def _limit(limit: int = Query(8, ge=1, le=50)) -> int:
    return limit


# ---- static paths first (before /{product_id}) ----
@router.get("", response_model=Page[ProductListItem], summary="List, search, filter, sort and paginate products")
def list_products(f: ProductFilters = Depends(product_filters),
                  page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                  db: Session = Depends(get_db)):
    rows, total = ProductRepository.list_page(db, f, page, page_size, public=True)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/list", response_model=Page[AdminProductListItem], dependencies=[Depends(require_admin)],
            summary="Admin product list (includes draft/archived)")
def admin_list_products(f: ProductFilters = Depends(product_filters),
                        status_: Optional[ProductStatus] = Query(None, alias="status"),
                        page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                        db: Session = Depends(get_db)):
    f.status = status_
    rows, total = ProductRepository.list_page(db, f, page, page_size, public=False)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/{product_id}", response_model=ProductOut, dependencies=[Depends(require_admin)],
            summary="Admin product detail (includes draft/archived)")
def admin_get_product(product_id: int, db: Session = Depends(get_db)):
    return svc.get_product(db, product_id, public=False)


@router.get("/new-arrivals", response_model=list[ProductListItem])
def new_arrivals(limit: int = Depends(_limit), db: Session = Depends(get_db)):
    return ProductRepository.new_arrivals(db, limit)


@router.get("/top-sellers", response_model=list[ProductListItem])
def top_sellers(limit: int = Depends(_limit), db: Session = Depends(get_db)):
    return ProductRepository.top_sellers(db, limit)


@router.get("/featured", response_model=list[ProductListItem])
def featured(limit: int = Depends(_limit), db: Session = Depends(get_db)):
    return ProductRepository.featured(db, limit)


@router.get("/dress-styles", response_model=list[str], summary="Distinct dress styles in use")
def dress_styles(db: Session = Depends(get_db)):
    return ProductRepository.dress_styles(db)


@router.get("/colors", response_model=list[ColorOut])
def list_colors(db: Session = Depends(get_db)):
    return AttributeRepository.colors(db)


@router.post("/colors", response_model=ColorOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_color(data: ColorCreate, db: Session = Depends(get_db)):
    return svc.create_color(db, data)


@router.get("/sizes", response_model=list[SizeOut])
def list_sizes(db: Session = Depends(get_db)):
    return AttributeRepository.sizes(db)


@router.post("/sizes", response_model=SizeOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_size(data: SizeCreate, db: Session = Depends(get_db)):
    return svc.create_size(db, data)


@router.get("/slug/{slug}", response_model=ProductOut)
def product_by_slug(slug: str, db: Session = Depends(get_db)):
    return svc.get_product_by_slug(db, slug)


# ---- by id ----
@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    return svc.get_product(db, product_id)


@router.get("/{product_id}/related", response_model=list[ProductListItem])
def related_products(product_id: int, limit: int = Query(4, ge=1, le=20), db: Session = Depends(get_db)):
    return ProductRepository.related(db, svc.get_product(db, product_id), limit)


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_product(data: ProductCreate, db: Session = Depends(get_db)):
    return svc.create_product(db, data)


@router.patch("/{product_id}", response_model=ProductOut, dependencies=[Depends(require_admin)])
def update_product(product_id: int, data: ProductUpdate, db: Session = Depends(get_db)):
    return svc.update_product(db, product_id, data)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_product(product_id: int, db: Session = Depends(get_db)):
    svc.delete_product(db, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- images ----
@router.post("/{product_id}/images", response_model=ProductOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_admin)], summary="Upload one or more images (JPEG/PNG/WebP, max 5 MB each)")
def upload_images(product_id: int, files: list[UploadFile] = File(...), alt_text: Optional[str] = Form(None),
                  db: Session = Depends(get_db)):
    return svc.add_images(db, product_id, files, alt_text)


@router.patch("/{product_id}/images/{image_id}", response_model=ProductOut, dependencies=[Depends(require_admin)],
              summary="Update image alt text or sort order")
def update_image(product_id: int, image_id: int, data: ImageUpdate, db: Session = Depends(get_db)):
    return svc.update_image(db, product_id, image_id, data)


@router.post("/{product_id}/images/{image_id}/primary", response_model=ProductOut, dependencies=[Depends(require_admin)])
def make_primary(product_id: int, image_id: int, db: Session = Depends(get_db)):
    return svc.set_primary_image(db, product_id, image_id)


@router.delete("/{product_id}/images/{image_id}", response_model=ProductOut, dependencies=[Depends(require_admin)])
def remove_image(product_id: int, image_id: int, db: Session = Depends(get_db)):
    return svc.remove_image(db, product_id, image_id)


# ---- variants ----
@router.post("/{product_id}/variants", response_model=ProductOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_admin)])
def add_variant(product_id: int, data: VariantCreate, db: Session = Depends(get_db)):
    return svc.add_variant(db, product_id, data)


@router.patch("/{product_id}/variants/{variant_id}", response_model=ProductOut, dependencies=[Depends(require_admin)])
def update_variant(product_id: int, variant_id: int, data: VariantUpdate, db: Session = Depends(get_db)):
    return svc.update_variant(db, product_id, variant_id, data)


@router.delete("/{product_id}/variants/{variant_id}", response_model=ProductOut, dependencies=[Depends(require_admin)])
def delete_variant(product_id: int, variant_id: int, db: Session = Depends(get_db)):
    return svc.delete_variant(db, product_id, variant_id)
