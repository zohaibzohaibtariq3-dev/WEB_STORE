from typing import Optional

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin
from app.repositories.catalog_repository import BrandRepository, paginate_meta
from app.schemas.catalog import BrandCreate, BrandOut, BrandUpdate, Page
from app.services import catalog_service as svc

router = APIRouter(prefix="/brands", tags=["Brands"])


@router.get("", response_model=Page[BrandOut], summary="List / search brands (use page for 'load more')")
def list_brands(q: Optional[str] = Query(None, description="Search by name"),
                featured: Optional[bool] = None,
                page: int = Query(1, ge=1), page_size: int = Query(12, ge=1, le=100),
                db: Session = Depends(get_db)):
    rows, total = BrandRepository.list_page(db, q, featured, True, page, page_size)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/slug/{slug}", response_model=BrandOut)
def brand_by_slug(slug: str, db: Session = Depends(get_db)):
    return svc.get_brand_by_slug(db, slug)


@router.get("/{brand_id}", response_model=BrandOut)
def get_brand(brand_id: int, db: Session = Depends(get_db)):
    return svc.get_brand(db, brand_id)


@router.post("", response_model=BrandOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_brand(data: BrandCreate, db: Session = Depends(get_db)):
    return svc.create_brand(db, data)


@router.patch("/{brand_id}", response_model=BrandOut, dependencies=[Depends(require_admin)])
def update_brand(brand_id: int, data: BrandUpdate, db: Session = Depends(get_db)):
    return svc.update_brand(db, brand_id, data)


@router.delete("/{brand_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_brand(brand_id: int, db: Session = Depends(get_db)):
    svc.delete_brand(db, brand_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{brand_id}/logo", response_model=BrandOut, dependencies=[Depends(require_admin)])
def upload_brand_logo(brand_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    return svc.set_brand_logo(db, brand_id, file)
