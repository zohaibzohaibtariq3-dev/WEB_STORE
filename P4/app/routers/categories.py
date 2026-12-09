from typing import Optional

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin
from app.repositories.catalog_repository import CategoryRepository, paginate_meta
from app.schemas.catalog import (CategoryCreate, CategoryOut, CategoryTree, CategoryUpdate, Page)
from app.services import catalog_service as svc

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=Page[CategoryOut], summary="List / search categories")
def list_categories(q: Optional[str] = Query(None, description="Search by name"),
                    parent_id: Optional[int] = None,
                    root_only: bool = False,
                    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                    db: Session = Depends(get_db)):
    rows, total = CategoryRepository.list_page(db, q, parent_id, root_only, True, page, page_size)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/tree", response_model=list[CategoryTree], summary="Parent/child category tree")
def categories_tree(db: Session = Depends(get_db)):
    return svc.category_tree(db)


@router.get("/slug/{slug}", response_model=CategoryOut)
def category_by_slug(slug: str, db: Session = Depends(get_db)):
    return svc.get_category_by_slug(db, slug)


@router.get("/{category_id}", response_model=CategoryOut)
def get_category(category_id: int, db: Session = Depends(get_db)):
    return svc.get_category(db, category_id)


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    return svc.create_category(db, data)


@router.patch("/{category_id}", response_model=CategoryOut, dependencies=[Depends(require_admin)])
def update_category(category_id: int, data: CategoryUpdate, db: Session = Depends(get_db)):
    return svc.update_category(db, category_id, data)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_category(category_id: int, db: Session = Depends(get_db)):
    svc.delete_category(db, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{category_id}/image", response_model=CategoryOut, dependencies=[Depends(require_admin)])
def upload_category_image(category_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    return svc.set_category_image(db, category_id, file)
