import os
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.models.catalog import Product, ProductVariant
from app.models.order import Order, OrderItem
from app.models.payment import Payment, Refund
from app.models.returns import ACTIVE_RETURN_STATUSES, RETURN_REASONS, ReturnImage, ReturnItem, ReturnRequest
from app.schemas.returns import (EligibilityItem, EligibilityOut, ReturnCreate, ReturnPolicyOut)
from app.services import events, order_service, payment_service
from app.services.pricing import money
from app.services.storage import delete_image, save_image_asset

MAX_IMAGES = 5
_LOAD = (selectinload(ReturnRequest.items).selectinload(ReturnItem.order_item), selectinload(ReturnRequest.images),
         selectinload(ReturnRequest.refund), selectinload(ReturnRequest.order))


def window_days() -> int:
    return int(os.getenv("RETURN_WINDOW_DAYS", "14"))


def policy() -> ReturnPolicyOut:
    return ReturnPolicyOut(window_days=window_days(), reasons=RETURN_REASONS, max_images=MAX_IMAGES,
                           notes="Returns are accepted for delivered orders within the return window. Refunds cover the "
                                 "items returned (minus their share of any promo discount); delivery fees are not refunded.")


def _utc(dt: datetime | None) -> datetime | None:
    return dt.replace(tzinfo=timezone.utc) if dt is not None and dt.tzinfo is None else dt


def _delivered_at(order: Order) -> datetime | None:
    stamps = [_utc(h.created_at) for h in order.status_history if h.to_status == "delivered" and h.created_at]
    return max(stamps) if stamps else None


def _active_qty(db: Session, order_id: int) -> dict[int, int]:
    rows = db.execute(select(ReturnItem.order_item_id, func.sum(ReturnItem.quantity))
                      .join(ReturnRequest, ReturnRequest.id == ReturnItem.return_id)
                      .where(ReturnRequest.order_id == order_id, ReturnRequest.status.in_(ACTIVE_RETURN_STATUSES))
                      .group_by(ReturnItem.order_item_id)).all()
    return {r[0]: int(r[1]) for r in rows}


def _check_eligibility(db: Session, order: Order) -> tuple[str | None, datetime | None, dict[int, int]]:
    used = _active_qty(db, order.id)
    deadline = None
    reason = None
    delivered = _delivered_at(order)
    if order.status != "delivered":
        reason = "Only delivered orders can be returned"
    elif delivered is None:
        reason = "Delivery date is unknown for this order"
    else:
        deadline = delivered + timedelta(days=window_days())
        if datetime.now(timezone.utc) > deadline:
            reason = f"The {window_days()}-day return window for this order has ended"
    if reason is None and not any(it.quantity - used.get(it.id, 0) > 0 for it in order.items):
        reason = "All items of this order already have return requests"
    return reason, deadline, used


def eligibility(db: Session, user_id, order_id: int) -> EligibilityOut:
    order = order_service.get_order(db, order_id, user_id=user_id)
    reason, deadline, used = _check_eligibility(db, order)
    return EligibilityOut(order_id=order.id, eligible=reason is None, reason=reason, window_days=window_days(),
                          return_deadline=deadline,
                          items=[EligibilityItem(order_item_id=i.id, product_name=i.product_name, color=i.color, size=i.size,
                                                 ordered=i.quantity, returnable=max(i.quantity - used.get(i.id, 0), 0))
                                 for i in order.items])


def refund_amount(order: Order, pairs: list[tuple[OrderItem, int]]) -> Decimal:
    """Item value minus the items' proportional share of the order's promo discount. Delivery fee is not refunded."""
    if order.product_discount is None or order.promo_discount is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This legacy order has no verified discount breakdown; contact support before calculating a refund",
        )
    items_value = sum((Decimal(i.unit_price) * q for i, q in pairs), Decimal("0"))
    goods_total = Decimal(order.subtotal) - Decimal(order.product_discount)
    if goods_total <= 0 or items_value <= 0:
        return money(0)
    share = items_value / goods_total
    return money(items_value - Decimal(order.promo_discount) * share)


# ---------------- queries ----------------
def get_return(db: Session, return_id: int, user_id=None) -> ReturnRequest:
    stmt = select(ReturnRequest).where(ReturnRequest.id == return_id).options(*_LOAD)
    if user_id is not None:
        stmt = stmt.where(ReturnRequest.user_id == user_id)
    ret = db.scalar(stmt)
    if ret is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Return request not found")
    return ret


def list_returns(db: Session, user_id, page: int, page_size: int, status_filter: str | None = None,
                 q: str | None = None, admin: bool = False):
    conds = []
    if not admin:
        conds.append(ReturnRequest.user_id == user_id)
    if status_filter and status_filter != "refunded":
        conds.append(ReturnRequest.status == status_filter)
    if status_filter == "refunded":
        conds += [ReturnRequest.status == "received", ReturnRequest.refund.has(Refund.status == "completed")]
    if q:
        conds.append(ReturnRequest.return_number.ilike(f"%{q.strip().upper()}%"))
    total = db.scalar(select(func.count(ReturnRequest.id)).where(*conds)) or 0
    rows = db.scalars(select(ReturnRequest).where(*conds).order_by(ReturnRequest.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)
                      .options(selectinload(ReturnRequest.order), selectinload(ReturnRequest.refund))).all()
    return rows, total


# ---------------- customer actions ----------------
def create_return(db: Session, user_id, data: ReturnCreate) -> ReturnRequest:
    # Serialize returnable-quantity checks for the whole order. Without this lock,
    # two requests could both observe the same remaining quantity and over-return.
    db.scalar(select(Order.id).where(Order.id == data.order_id, Order.user_id == user_id).with_for_update())
    order = order_service.get_order(db, data.order_id, user_id=user_id)
    reason, _, used = _check_eligibility(db, order)
    if reason:
        raise HTTPException(status.HTTP_409_CONFLICT, reason)
    by_id = {i.id: i for i in order.items}
    pairs = []
    for it in data.items:
        order_item = by_id.get(it.order_item_id)
        if order_item is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Item {it.order_item_id} is not part of this order")
        remaining = order_item.quantity - used.get(order_item.id, 0)
        if it.quantity > remaining:
            raise HTTPException(status.HTTP_409_CONFLICT,
                                f"You can return at most {max(remaining, 0)} of '{order_item.product_name}'")
        pairs.append((order_item, it.quantity))
    ret = ReturnRequest(return_number=f"RET-{datetime.now(timezone.utc):%y%m%d}-{secrets.token_hex(3).upper()}",
                        order_id=order.id, user_id=user_id, status="requested", reason=data.reason,
                        description=data.description, estimated_refund=refund_amount(order, pairs))
    for order_item, qty in pairs:
        ret.items.append(ReturnItem(order_item_id=order_item.id, quantity=qty))
    db.add(ret)
    db.commit()
    events.emit("return.requested", return_id=ret.id, user_id=user_id, order_id=order.id)
    return get_return(db, ret.id, user_id)


def add_images(db: Session, user_id, return_id: int, files: list[UploadFile]) -> ReturnRequest:
    ret = get_return(db, return_id, user_id)
    if ret.status != "requested":
        raise HTTPException(status.HTTP_409_CONFLICT, "Evidence can only be added while the request is pending review")
    if len(ret.images) + len(files) > MAX_IMAGES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"At most {MAX_IMAGES} images per return request")
    saved = []
    try:
        for f in files:
            saved.append(save_image_asset(f, "returns"))
    except Exception:
        db.rollback()
        for image in saved:
            delete_image(image.url, image.public_id)
        raise
    for image in saved:
        ret.images.append(ReturnImage(url=image.url, storage_public_id=image.public_id))
    try:
        db.commit()
    except Exception:
        db.rollback()
        for image in saved:
            delete_image(image.url, image.public_id)
        raise
    return get_return(db, return_id, user_id)


def cancel_return(db: Session, user_id, return_id: int) -> ReturnRequest:
    ret = get_return(db, return_id, user_id)
    if ret.status != "requested":
        raise HTTPException(status.HTTP_409_CONFLICT, f"A '{ret.effective_status}' return can no longer be cancelled")
    ret.status = "cancelled"
    db.commit()
    events.emit("return.status_changed", return_id=ret.id, user_id=ret.user_id, status="cancelled")
    return ret


def refund_history(db: Session, user_id, page: int, page_size: int):
    mine = select(Order.id).where(Order.user_id == user_id)
    total = db.scalar(select(func.count(Refund.id)).where(Refund.order_id.in_(mine))) or 0
    rows = db.scalars(select(Refund).where(Refund.order_id.in_(mine)).order_by(Refund.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return rows, total


def request_cancelled_order_refund(db: Session, user_id, order_id: int) -> Refund:
    order = order_service.get_order(db, order_id, user_id=user_id)
    if order.status != "cancelled":
        raise HTTPException(status.HTTP_409_CONFLICT, "Refund requests this way are only for cancelled orders")
    payment = _lock_payment_for_refund(db, _paid_payment(order))
    if payment is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "There is no confirmed payment on this order to refund")
    remaining = _refundable(payment)
    if any(r.status == "pending" for r in payment.refunds):
        raise HTTPException(status.HTTP_409_CONFLICT, "A refund for this order is already being processed")
    if remaining <= 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "This payment has already been fully refunded")
    refund = Refund(payment_id=payment.id, order_id=order.id, amount=remaining, status="pending", created_by=user_id,
                    reason="Refund requested for cancelled order")
    db.add(refund)
    db.commit()
    return refund


# ---------------- admin actions ----------------
def _paid_payment(order: Order) -> Payment | None:
    return next((p for p in reversed(order.payments) if p.status in ("paid", "partially_refunded")), None)


def _refundable(payment: Payment) -> Decimal:
    taken = sum((r.amount for r in payment.refunds if r.status in ("pending", "completed")), Decimal("0"))
    return money(payment.amount) - money(taken)


def _lock_payment_for_refund(db: Session, payment: Payment | None) -> Payment | None:
    if payment is None:
        return None
    return db.scalar(
        select(Payment).where(Payment.id == payment.id).with_for_update()
        .options(selectinload(Payment.refunds))
        .execution_options(populate_existing=True)
    )


def _set(db: Session, ret: ReturnRequest, new_status: str, note: str | None):
    ret.status = new_status
    if note:
        ret.admin_note = note


def approve(db: Session, return_id: int, note: str | None) -> ReturnRequest:
    ret = get_return(db, return_id)
    if ret.status != "requested":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot approve a '{ret.effective_status}' return")
    _set(db, ret, "approved", note)
    db.commit()
    events.emit("return.status_changed", return_id=ret.id, user_id=ret.user_id, status="approved")
    return ret


def reject(db: Session, return_id: int, note: str) -> ReturnRequest:
    ret = get_return(db, return_id)
    if ret.status != "requested":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot reject a '{ret.effective_status}' return")
    _set(db, ret, "rejected", note)
    db.commit()
    events.emit("return.status_changed", return_id=ret.id, user_id=ret.user_id, status="rejected")
    return ret


def receive(db: Session, return_id: int, restock: bool, note: str | None, actor_id) -> ReturnRequest:
    """Goods are back: restock (optional), create the pending refund, and mark the order returned if everything came back."""
    ret = get_return(db, return_id)
    # Refresh under a row lock so parallel receive requests cannot issue a
    # duplicate refund or restock the same returned quantities twice.
    db.refresh(ret, with_for_update=True)
    if ret.status != "approved":
        raise HTTPException(status.HTTP_409_CONFLICT, "Only approved returns can be marked as received")
    order = order_service.get_order(db, ret.order_id)
    pairs = [(i.order_item, i.quantity) for i in ret.items]
    amount = refund_amount(order, pairs)
    if amount > 0:
        payment = _lock_payment_for_refund(db, _paid_payment(order))
        if payment is None:
            raise HTTPException(status.HTTP_409_CONFLICT,
                                "No confirmed payment found for this order, so a refund cannot be created yet")
        if amount > _refundable(payment):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Refund {amount} exceeds the refundable balance")
        refund = Refund(payment_id=payment.id, order_id=order.id, amount=amount, status="pending", created_by=actor_id,
                        reason=f"Return {ret.return_number}")
        db.add(refund)
        db.flush()
        ret.refund_id = refund.id
        ret.refund = refund
    if restock:
        for order_item, qty in pairs:
            if order_item.variant_id is not None:
                db.execute(update(ProductVariant).where(ProductVariant.id == order_item.variant_id)
                           .values(stock_quantity=ProductVariant.stock_quantity + qty).execution_options(synchronize_session=False))
            if order_item.product_id is not None:
                db.execute(update(Product).where(Product.id == order_item.product_id)
                           .values(stock_quantity=Product.stock_quantity + qty).execution_options(synchronize_session=False))
    _set(db, ret, "received", note)
    db.flush()
    received = {}
    for r in db.scalars(select(ReturnRequest).where(ReturnRequest.order_id == order.id, ReturnRequest.status == "received")
                        .options(selectinload(ReturnRequest.items))):
        for it in r.items:
            received[it.order_item_id] = received.get(it.order_item_id, 0) + it.quantity
    if order.status == "delivered" and all(received.get(i.id, 0) >= i.quantity for i in order.items):
        order_service.change_status(db, order, "returned", actor_id=actor_id, note=f"All items returned ({ret.return_number})")
    db.commit()
    events.emit("return.status_changed", return_id=ret.id, user_id=ret.user_id, status="received")
    return get_return(db, return_id)


def complete_refund(db: Session, return_id: int, provider_reference: str | None, actor_id) -> ReturnRequest:
    ret = get_return(db, return_id)
    if ret.status != "received" or ret.refund is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This return has no pending refund to complete")
    payment_service.complete_refund(db, ret.refund_id, provider_reference)
    order = order_service.get_order(db, ret.order_id)
    still_pending = db.scalar(select(Refund.id).where(Refund.order_id == order.id, Refund.status == "pending"))
    if order.status == "returned" and not still_pending:
        order_service.change_status(db, order, "refunded", actor_id=actor_id, note=f"Refund completed ({ret.return_number})")
        db.commit()
    events.emit("return.status_changed", return_id=ret.id, user_id=ret.user_id, status="refunded")
    return get_return(db, return_id)
