from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, selectinload

from app.models.catalog import Product, ProductVariant
from app.models.order import Order, OrderStatusHistory, USER_CANCELLABLE
from app.models.promo import PromoCode, PromoCodeUsage
from app.services import cart_service, events

TRANSITIONS: dict[str, tuple[str, ...]] = {
    "pending": ("confirmed", "cancelled"),
    "confirmed": ("processing", "cancelled"),
    "processing": ("shipped", "cancelled"),
    "shipped": ("delivered", "returned"),
    "delivered": ("returned",),
    "returned": ("refunded",),
    "cancelled": ("refunded",),
    "refunded": (),
}
_LOAD = (selectinload(Order.items), selectinload(Order.status_history), selectinload(Order.payments))


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------- queries ----------------
def get_order(db: Session, order_id: int, user_id=None) -> Order:
    stmt = select(Order).where(Order.id == order_id).options(*_LOAD)
    if user_id is not None:
        stmt = stmt.where(Order.user_id == user_id)
    order = db.scalar(stmt)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order


def get_order_by_number(db: Session, number: str, user_id) -> Order:
    order = db.scalar(select(Order).where(Order.order_number == number.upper(), Order.user_id == user_id).options(*_LOAD))
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order


def list_orders(db: Session, user_id, page: int, page_size: int, status_filter: str | None = None,
                payment_status: str | None = None, q: str | None = None, admin: bool = False):
    conds = []
    if not admin:
        conds.append(Order.user_id == user_id)
    if status_filter:
        conds.append(Order.status == status_filter)
    if payment_status:
        conds.append(Order.payment_status == payment_status)
    if q:
        conds.append(Order.order_number.ilike(f"%{q.strip().upper()}%"))
    total = db.scalar(select(func.count(Order.id)).where(*conds)) or 0
    rows = db.scalars(select(Order).where(*conds).order_by(Order.id.desc()).offset((page - 1) * page_size)
                      .limit(page_size).options(selectinload(Order.items))).all()
    return rows, total


# ---------------- stock / promo helpers ----------------
def reserve_stock(db: Session, product_id: int, variant_id: int | None, qty: int) -> bool:
    """Atomic conditional decrement; returns False when there is not enough stock (never goes negative)."""
    if variant_id is not None:
        r = db.execute(update(ProductVariant).where(ProductVariant.id == variant_id, ProductVariant.stock_quantity >= qty)
                       .values(stock_quantity=ProductVariant.stock_quantity - qty).execution_options(synchronize_session=False))
        if r.rowcount != 1:
            return False
    r = db.execute(update(Product).where(Product.id == product_id, Product.stock_quantity >= qty)
                   .values(stock_quantity=Product.stock_quantity - qty).execution_options(synchronize_session=False))
    return r.rowcount == 1


def restore_stock(db: Session, order: Order) -> None:
    for it in order.items:
        if it.variant_id is not None:
            db.execute(update(ProductVariant).where(ProductVariant.id == it.variant_id)
                       .values(stock_quantity=ProductVariant.stock_quantity + it.quantity)
                       .execution_options(synchronize_session=False))
        if it.product_id is not None:
            db.execute(update(Product).where(Product.id == it.product_id)
                       .values(stock_quantity=Product.stock_quantity + it.quantity)
                       .execution_options(synchronize_session=False))


def _release_promo(db: Session, order: Order) -> None:
    usages = db.scalars(select(PromoCodeUsage).where(PromoCodeUsage.order_id == order.id)).all()
    for u in usages:
        db.execute(update(PromoCode).where(PromoCode.id == u.promo_code_id, PromoCode.used_count > 0)
                   .values(used_count=PromoCode.used_count - 1).execution_options(synchronize_session=False))
        db.delete(u)


# ---------------- status machine ----------------
def change_status(db: Session, order: Order, to_status: str, actor_id=None, note: str | None = None,
                  cancel_reason: str | None = None) -> None:
    allowed = TRANSITIONS.get(order.status, ())
    if to_status not in allowed:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot change an order from '{order.status}' to '{to_status}'"
                            + (f" (allowed: {', '.join(allowed)})" if allowed else ""))
    previous = order.status
    order.status = to_status
    order.status_history.append(OrderStatusHistory(from_status=previous, to_status=to_status, note=note,
                                                   changed_by=actor_id))
    if to_status == "cancelled":
        order.cancelled_at = _now()
        order.cancel_reason = cancel_reason or note
        restore_stock(db, order)
        _release_promo(db, order)
        for p in order.payments:
            if p.status in ("pending", "awaiting_confirmation"):
                p.status = "cancelled"
        if order.payment_status in ("pending", "awaiting_confirmation", "failed"):
            order.payment_status = "cancelled"
    elif to_status == "delivered":
        for it in order.items:
            if it.product_id is not None:
                db.execute(update(Product).where(Product.id == it.product_id)
                           .values(sold_count=Product.sold_count + it.quantity).execution_options(synchronize_session=False))
        for p in order.payments:  # cash is collected by the courier on delivery
            if p.method_code == "cod" and p.status == "pending":
                p.status, p.paid_at = "paid", _now()
                order.payment_status = "paid"
    db.flush()


def admin_update_status(db: Session, order_id: int, to_status: str, actor_id, note: str | None) -> Order:
    order = get_order(db, order_id)
    previous = order.status
    change_status(db, order, to_status, actor_id=actor_id, note=note)
    db.commit()
    events.emit("order.status_changed", order_id=order.id, user_id=order.user_id, order_number=order.order_number,
                from_status=previous, to_status=to_status)
    return order


def cancel_order(db: Session, user_id, order_id: int, reason: str | None) -> Order:
    order = get_order(db, order_id, user_id=user_id)
    if order.status not in USER_CANCELLABLE:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"An order that is '{order.status}' can no longer be cancelled. Please contact support.")
    previous = order.status
    change_status(db, order, "cancelled", actor_id=user_id, note="Cancelled by customer", cancel_reason=reason)
    db.commit()
    events.emit("order.status_changed", order_id=order.id, user_id=order.user_id, order_number=order.order_number,
                from_status=previous, to_status="cancelled")
    return order


# ---------------- reorder ----------------
def reorder(db: Session, user_id, order_id: int):
    order = get_order(db, order_id, user_id=user_id)
    added, skipped = 0, []
    for it in order.items:
        if it.product_id is None:
            skipped.append({"product_name": it.product_name, "reason": "Product is no longer available"})
            continue
        product = db.get(Product, it.product_id)
        variant = db.get(ProductVariant, it.variant_id) if it.variant_id else None
        if it.variant_id and variant is None:
            skipped.append({"product_name": it.product_name, "reason": "This color/size is no longer available"})
            continue
        try:
            cart_service.add_item(db, user_id, it.product_id, it.quantity, variant.color_id if variant else None,
                                  variant.size_id if variant else None, commit=False)
            added += 1
        except HTTPException as exc:
            skipped.append({"product_name": it.product_name, "reason": str(exc.detail)})
    db.commit()
    return cart_service.view_cart(db, user_id), added, skipped
