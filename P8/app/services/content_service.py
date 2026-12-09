from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.content import Faq, WebsiteContent
from app.schemas.content import FaqCreate, FaqUpdate, PageCreate, PageUpdate


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------- FAQ ----------------
def list_faqs(db: Session, published_only: bool, category: str | None, q: str | None, page: int, page_size: int):
    conds = []
    if published_only:
        conds.append(Faq.is_published.is_(True))
    if category:
        conds.append(func.lower(Faq.category) == category.lower())
    if q:
        like = f"%{q.strip()}%"
        conds.append(Faq.question.ilike(like) | Faq.answer.ilike(like))
    total = db.scalar(select(func.count(Faq.id)).where(*conds)) or 0
    rows = db.scalars(select(Faq).where(*conds).order_by(Faq.sort_order, Faq.id)
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return rows, total


def _get_faq(db: Session, faq_id: int) -> Faq:
    faq = db.get(Faq, faq_id)
    if faq is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "FAQ not found")
    return faq


def create_faq(db: Session, data: FaqCreate) -> Faq:
    faq = Faq(**data.model_dump())
    db.add(faq)
    db.commit()
    return faq


def update_faq(db: Session, faq_id: int, data: FaqUpdate) -> Faq:
    faq = _get_faq(db, faq_id)
    for k, v in data.model_dump(exclude_unset=True).items():
        if v is None and k in ("question", "answer", "sort_order", "is_published"):
            continue
        setattr(faq, k, v)
    db.commit()
    return faq


def delete_faq(db: Session, faq_id: int) -> None:
    db.delete(_get_faq(db, faq_id))
    db.commit()


# ---------------- pages ----------------
def get_page(db: Session, slug: str, published_only: bool = True) -> WebsiteContent:
    page = db.scalar(select(WebsiteContent).where(WebsiteContent.slug == slug))
    if page is None or (published_only and not page.is_published):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Page not found")
    return page


def list_pages(db: Session, published_only: bool, page_type: str | None):
    stmt = select(WebsiteContent).order_by(WebsiteContent.page_type, WebsiteContent.slug)
    if published_only:
        stmt = stmt.where(WebsiteContent.is_published.is_(True))
    if page_type:
        stmt = stmt.where(WebsiteContent.page_type == page_type)
    return list(db.scalars(stmt))


def create_page(db: Session, data: PageCreate) -> WebsiteContent:
    if db.scalar(select(WebsiteContent.id).where(WebsiteContent.slug == data.slug)):
        raise HTTPException(status.HTTP_409_CONFLICT, "A page with this slug already exists")
    page = WebsiteContent(**data.model_dump(), published_at=_now() if data.is_published else None)
    db.add(page)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A page with this slug already exists")
    return page


def update_page(db: Session, slug: str, data: PageUpdate) -> WebsiteContent:
    page = get_page(db, slug, published_only=False)
    changes = data.model_dump(exclude_unset=True)
    for k, v in changes.items():
        if v is None and k in ("page_type", "title", "is_published"):
            continue
        setattr(page, k, v)
    if changes.get("is_published") is True and page.published_at is None:
        page.published_at = _now()
    db.commit()
    return page


def set_published(db: Session, slug: str, published: bool) -> WebsiteContent:
    page = get_page(db, slug, published_only=False)
    page.is_published = published
    if published:
        page.published_at = _now()
    db.commit()
    return page


def delete_page(db: Session, slug: str) -> None:
    db.delete(get_page(db, slug, published_only=False))
    db.commit()
