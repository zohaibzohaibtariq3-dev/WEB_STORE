from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.content import (FaqCreate, FaqOut, FaqUpdate, PageCreate, PageOut, PageSummary, PageType, PageUpdate)
from app.services import content_service as svc

router = APIRouter(prefix="/content", tags=["Website content"])
admin = [Depends(require_admin)]


# ---- FAQ ----
@router.get("/faqs", response_model=Page[FaqOut], summary="Published FAQs")
def faqs(category: Optional[str] = None, q: Optional[str] = None, page: int = Query(1, ge=1),
         page_size: int = Query(50, ge=1, le=100), db: Session = Depends(get_db)):
    rows, total = svc.list_faqs(db, True, category, q, page, page_size)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/faqs/admin", response_model=Page[FaqOut], dependencies=admin, summary="Admin: all FAQs incl. unpublished")
def faqs_admin(category: Optional[str] = None, q: Optional[str] = None, page: int = Query(1, ge=1),
               page_size: int = Query(50, ge=1, le=100), db: Session = Depends(get_db)):
    rows, total = svc.list_faqs(db, False, category, q, page, page_size)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.post("/faqs", response_model=FaqOut, status_code=status.HTTP_201_CREATED, dependencies=admin)
def create_faq(data: FaqCreate, db: Session = Depends(get_db)):
    return svc.create_faq(db, data)


@router.patch("/faqs/{faq_id}", response_model=FaqOut, dependencies=admin)
def update_faq(faq_id: int, data: FaqUpdate, db: Session = Depends(get_db)):
    return svc.update_faq(db, faq_id, data)


@router.delete("/faqs/{faq_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin)
def delete_faq(faq_id: int, db: Session = Depends(get_db)):
    svc.delete_faq(db, faq_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- pages (policies, terms, delivery details, support & company info, banners) ----
@router.get("/pages", response_model=list[PageSummary], summary="Published pages")
def pages(type: Optional[PageType] = None, db: Session = Depends(get_db)):
    return svc.list_pages(db, True, type)


@router.get("/pages/admin", response_model=list[PageSummary], dependencies=admin, summary="Admin: all pages incl. drafts")
def pages_admin(type: Optional[PageType] = None, db: Session = Depends(get_db)):
    return svc.list_pages(db, False, type)


@router.get("/pages/admin/{slug}", response_model=PageOut, dependencies=admin)
def page_admin(slug: str, db: Session = Depends(get_db)):
    return svc.get_page(db, slug, published_only=False)


@router.get("/pages/{slug}", response_model=PageOut, summary="A published page, e.g. privacy-policy")
def page(slug: str, db: Session = Depends(get_db)):
    return svc.get_page(db, slug)


@router.post("/pages", response_model=PageOut, status_code=status.HTTP_201_CREATED, dependencies=admin)
def create_page(data: PageCreate, db: Session = Depends(get_db)):
    return svc.create_page(db, data)


@router.patch("/pages/{slug}", response_model=PageOut, dependencies=admin)
def update_page(slug: str, data: PageUpdate, db: Session = Depends(get_db)):
    return svc.update_page(db, slug, data)


@router.post("/pages/{slug}/publish", response_model=PageOut, dependencies=admin)
def publish(slug: str, db: Session = Depends(get_db)):
    return svc.set_published(db, slug, True)


@router.post("/pages/{slug}/unpublish", response_model=PageOut, dependencies=admin)
def unpublish(slug: str, db: Session = Depends(get_db)):
    return svc.set_published(db, slug, False)


@router.delete("/pages/{slug}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin)
def delete_page(slug: str, db: Session = Depends(get_db)):
    svc.delete_page(db, slug)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
