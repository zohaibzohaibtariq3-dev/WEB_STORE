from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.promo import PromoCode, PromoCodeUsage
from app.schemas.shopping import PromoCreate, PromoUpdate
from app.services.pricing import money


def _utc(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def normalize_code(code: str) -> str:
    return code.strip().upper()


def get_by_code(db: Session, code: str) -> PromoCode | None:
    return db.scalar(select(PromoCode).where(PromoCode.code == normalize_code(code)))


def user_usage_count(db: Session, promo_id: int, user_id) -> int:
    return db.scalar(select(func.count(PromoCodeUsage.id)).where(
        PromoCodeUsage.promo_code_id == promo_id, PromoCodeUsage.user_id == user_id)) or 0


def check(db: Session, promo: PromoCode, user_id, merchandise_total: Decimal, now: datetime | None = None) -> str | None:
    """Return a user-facing error message, or None when the code is usable."""
    now = now or datetime.now(timezone.utc)
    if not promo.is_active:
        return "This promo code is not active"
    if promo.starts_at and now < _utc(promo.starts_at):
        return "This promo code is not valid yet"
    if promo.expires_at and now > _utc(promo.expires_at):
        return "This promo code has expired"
    if promo.usage_limit is not None and promo.used_count >= promo.usage_limit:
        return "This promo code has reached its usage limit"
    if promo.per_user_limit is not None and user_usage_count(db, promo.id, user_id) >= promo.per_user_limit:
        return "You have already used this promo code the maximum number of times"
    if merchandise_total < promo.min_order_amount:
        return f"A minimum order of {money(promo.min_order_amount)} is required for this promo code"
    return None


def discount_for(promo: PromoCode, merchandise_total: Decimal) -> Decimal:
    if promo.discount_type == "percentage":
        amount = money(merchandise_total * promo.discount_value / Decimal(100))
        if promo.max_discount_amount is not None:
            amount = min(amount, money(promo.max_discount_amount))
    else:
        amount = money(promo.discount_value)
    return min(amount, merchandise_total)


def evaluate(db: Session, promo: PromoCode | None, user_id, merchandise_total: Decimal) -> tuple[Decimal, str | None]:
    """(discount, error). A cart keeps its code attached; if it stops being valid the discount is 0 + message."""
    if promo is None:
        return money(0), None
    error = check(db, promo, user_id, merchandise_total)
    if error:
        return money(0), error
    return discount_for(promo, merchandise_total), None


def validate_code(db: Session, code: str, user_id, merchandise_total: Decimal) -> tuple[PromoCode, Decimal]:
    promo = get_by_code(db, code)
    if promo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invalid promo code")
    error = check(db, promo, user_id, merchandise_total)
    if error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, error)
    return promo, discount_for(promo, merchandise_total)


def record_usage(db: Session, promo: PromoCode, user_id, order_id: int | None, discount_amount: Decimal) -> None:
    """For Phase 6: call inside the order-creation transaction. Atomically enforces the global usage limit."""
    stmt = update(PromoCode).where(PromoCode.id == promo.id)
    if promo.usage_limit is not None:
        stmt = stmt.where(PromoCode.used_count < promo.usage_limit)
    result = db.execute(stmt.values(used_count=PromoCode.used_count + 1))
    if result.rowcount == 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This promo code has reached its usage limit")
    db.add(PromoCodeUsage(promo_code_id=promo.id, user_id=user_id, order_id=order_id,
                          discount_amount=money(discount_amount)))
    db.flush()


# ---------------- admin CRUD ----------------
def _commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Promo code already exists")


def get_promo(db: Session, promo_id: int) -> PromoCode:
    promo = db.get(PromoCode, promo_id)
    if promo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Promo code not found")
    return promo


def create_promo(db: Session, data: PromoCreate) -> PromoCode:
    if get_by_code(db, data.code):
        raise HTTPException(status.HTTP_409_CONFLICT, "Promo code already exists")
    promo = PromoCode(**{**data.model_dump(), "code": normalize_code(data.code)})
    db.add(promo)
    _commit(db)
    db.refresh(promo)
    return promo


def update_promo(db: Session, promo_id: int, data: PromoUpdate) -> PromoCode:
    promo = get_promo(db, promo_id)
    changes = data.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(promo, k, v)
    if promo.discount_type == "percentage" and promo.discount_value > 100:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Percentage discount cannot exceed 100")
    if promo.starts_at and promo.expires_at and _utc(promo.expires_at) <= _utc(promo.starts_at):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "expires_at must be after starts_at")
    _commit(db)
    db.refresh(promo)
    return promo


def delete_promo(db: Session, promo_id: int) -> None:
    promo = get_promo(db, promo_id)
    if db.scalar(select(func.count(PromoCodeUsage.id)).where(PromoCodeUsage.promo_code_id == promo.id)):
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "This code has been used on orders; deactivate it instead of deleting")
    db.delete(promo)
    _commit(db)
