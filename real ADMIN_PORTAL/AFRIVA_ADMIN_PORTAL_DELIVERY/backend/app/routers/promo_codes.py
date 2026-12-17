from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.models.promo import PromoCode
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.shopping import PromoCodeIn, PromoCreate, PromoOut, PromoUpdate, PromoValidateOut
from app.services import cart_service, promo_service as svc

router = APIRouter(prefix="/promo-codes", tags=["Promo codes"])


@router.post("/validate", response_model=PromoValidateOut,
             summary="Check a code against your current cart without applying it")
def validate(data: PromoCodeIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    promo, amount = cart_service.preview_promo(db, user.id, data.code)
    return PromoValidateOut(code=promo.code, discount_type=promo.discount_type, discount_amount=amount)


@router.get("", response_model=Page[PromoOut], dependencies=[Depends(require_admin)], summary="Admin: list promo codes")
def list_promos(q: Optional[str] = None, is_active: Optional[bool] = None,
                page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    conds = []
    if q:
        conds.append(PromoCode.code.ilike(f"%{q.strip().upper()}%"))
    if is_active is not None:
        conds.append(PromoCode.is_active.is_(is_active))
    total = db.scalar(select(func.count(PromoCode.id)).where(*conds)) or 0
    rows = db.scalars(select(PromoCode).where(*conds).order_by(PromoCode.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.post("", response_model=PromoOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_promo(data: PromoCreate, db: Session = Depends(get_db)):
    return svc.create_promo(db, data)


@router.get("/{promo_id}", response_model=PromoOut, dependencies=[Depends(require_admin)])
def get_promo(promo_id: int, db: Session = Depends(get_db)):
    return svc.get_promo(db, promo_id)


@router.patch("/{promo_id}", response_model=PromoOut, dependencies=[Depends(require_admin)])
def update_promo(promo_id: int, data: PromoUpdate, db: Session = Depends(get_db)):
    return svc.update_promo(db, promo_id, data)


@router.delete("/{promo_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_promo(promo_id: int, db: Session = Depends(get_db)):
    svc.delete_promo(db, promo_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
