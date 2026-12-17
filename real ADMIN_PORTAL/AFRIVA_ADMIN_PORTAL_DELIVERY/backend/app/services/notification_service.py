"""In-app notifications + the event handlers that create them.

Call `register_event_handlers()` once at app startup (see PHASE8_README) so order / payment / delivery / return
events from Phases 6-7 become notifications. Handlers run after the originating transaction committed and use their
own short DB session (`session_factory`, default: the app's `get_db`).
"""
import contextlib
import logging
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.engagement import Notification, Review
from app.models.order import Order, OrderItem, OrderStatusHistory
from app.models.returns import ReturnRequest
from app.services import events

logger = logging.getLogger(__name__)
_session_factory = None


# ---------------- core ----------------
def create(db: Session, user_id, type_: str, title: str, message: str, data: dict | None = None,
           dedupe_key: str | None = None) -> Notification | None:
    """Adds a notification (returns None if the dedupe_key already exists). Caller commits."""
    note = Notification(user_id=user_id, type=type_, title=title[:150], message=message[:500], data=data,
                        dedupe_key=dedupe_key)
    try:
        with db.begin_nested():
            db.add(note)
    except IntegrityError:
        return None
    return note


def list_for_user(db: Session, user_id, page: int, page_size: int, unread_only: bool = False, type_: str | None = None):
    conds = [Notification.user_id == user_id]
    if unread_only:
        conds.append(Notification.is_read.is_(False))
    if type_:
        conds.append(Notification.type == type_)
    total = db.scalar(select(func.count(Notification.id)).where(*conds)) or 0
    rows = db.scalars(select(Notification).where(*conds).order_by(Notification.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return rows, total


def unread_count(db: Session, user_id) -> int:
    return db.scalar(select(func.count(Notification.id)).where(Notification.user_id == user_id,
                                                                Notification.is_read.is_(False))) or 0


def _owned(db: Session, user_id, notification_id: int) -> Notification:
    note = db.scalar(select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id))
    if note is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    return note


def mark_read(db: Session, user_id, notification_id: int) -> Notification:
    note = _owned(db, user_id, notification_id)
    if not note.is_read:
        note.is_read, note.read_at = True, datetime.now(timezone.utc)
        db.commit()
    return note


def mark_all_read(db: Session, user_id) -> int:
    result = db.execute(update(Notification).where(Notification.user_id == user_id, Notification.is_read.is_(False))
                        .values(is_read=True, read_at=datetime.now(timezone.utc)).execution_options(synchronize_session=False))
    db.commit()
    return result.rowcount or 0


def delete(db: Session, user_id, notification_id: int) -> None:
    db.delete(_owned(db, user_id, notification_id))
    db.commit()


def admin_list(db: Session, page: int, page_size: int, user_id=None, type_: str | None = None):
    conds = []
    if user_id is not None:
        conds.append(Notification.user_id == user_id)
    if type_:
        conds.append(Notification.type == type_)
    total = db.scalar(select(func.count(Notification.id)).where(*conds)) or 0
    rows = db.scalars(select(Notification).where(*conds).order_by(Notification.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return rows, total


def admin_send(db: Session, user_id, type_: str, title: str, message: str) -> Notification:
    note = create(db, user_id, type_, title, message)
    db.commit()
    return note


def send_review_reminders(db: Session, days: int = 3, batch: int = 500) -> int:
    """For orders delivered at least `days` ago: one reminder per (user, product) that has no review yet.
    Safe to run repeatedly (dedupe key); schedule it daily with cron / a task runner."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    delivered = (select(OrderStatusHistory.order_id, func.max(OrderStatusHistory.created_at).label("at"))
                 .where(OrderStatusHistory.to_status == "delivered").group_by(OrderStatusHistory.order_id).subquery())
    rows = db.execute(
        select(Order.user_id, OrderItem.product_id, func.max(OrderItem.product_name), func.max(Order.id))
        .join(OrderItem, OrderItem.order_id == Order.id).join(delivered, delivered.c.order_id == Order.id)
        .where(Order.status == "delivered", delivered.c.at <= cutoff, OrderItem.product_id.is_not(None))
        .where(~select(Review.id).where(Review.user_id == Order.user_id, Review.product_id == OrderItem.product_id).exists())
        .group_by(Order.user_id, OrderItem.product_id).limit(batch)).all()
    created = 0
    for user_id, product_id, name, order_id in rows:
        note = create(db, user_id, "review_reminder", "How was your purchase?",
                      f"Tell other shoppers what you think of {name}.",
                      {"product_id": product_id, "order_id": order_id}, dedupe_key=f"review-reminder:{product_id}")
        created += 1 if note is not None else 0
    db.commit()
    return created


# ---------------- event handlers ----------------
_ORDER_TEXT = {
    "confirmed": ("Order confirmed", "Your order {n} has been confirmed."),
    "processing": ("Order being prepared", "We are preparing your order {n}."),
    "shipped": ("Order shipped", "Your order {n} is on its way."),
    "delivered": ("Order delivered", "Your order {n} has been delivered. Enjoy!"),
    "cancelled": ("Order cancelled", "Your order {n} has been cancelled."),
    "returned": ("Order returned", "Your order {n} is marked as returned."),
    "refunded": ("Order refunded", "Your order {n} has been refunded."),
}
_DELIVERY_TEXT = {
    "out_for_delivery": ("Out for delivery", "Your order {n} is out for delivery today."),
    "delivery_failed": ("Delivery attempt failed", "We could not deliver order {n}. We will try again soon."),
}
_RETURN_TEXT = {
    "approved": ("Return approved", "Your return {r} was approved. Please send the items back."),
    "rejected": ("Return rejected", "Your return {r} was not approved. Open it for details."),
    "received": ("Return received", "We received your return {r}. Your refund is being processed."),
    "refunded": ("Refund completed", "The refund for return {r} has been paid out."),
    "cancelled": ("Return cancelled", "Your return {r} was cancelled."),
}


@contextlib.contextmanager
def _session():
    if _session_factory is not None:
        db = _session_factory()
        try:
            yield db
        finally:
            db.close()
    else:  # default: the application's own dependency
        from app.core.database import get_db
        gen = get_db()
        db = next(gen)
        try:
            yield db
        finally:
            gen.close()


def _safe(fn):
    def wrapper(**kw):
        try:
            with _session() as db:
                fn(db, **kw)
                db.commit()
        except Exception:  # noqa: BLE001 - notifications must never break the main flow
            logger.exception("notification handler %s failed", fn.__name__)
    wrapper.__name__ = fn.__name__
    return wrapper


@_safe
def _on_order_placed(db, order_id, user_id, order_number, **_):
    create(db, user_id, "order", "Order placed", f"Thanks! Your order {order_number} has been placed.",
           {"order_id": order_id, "order_number": order_number})


@_safe
def _on_order_status(db, order_id, user_id, order_number, to_status, **_):
    text = _ORDER_TEXT.get(to_status)
    if text:
        create(db, user_id, "order", text[0], text[1].format(n=order_number),
               {"order_id": order_id, "order_number": order_number, "status": to_status})


@_safe
def _on_payment(db, payment_id, order_id, user_id, _paid=True, **_):
    number = db.scalar(select(Order.order_number).where(Order.id == order_id))
    if _paid:
        create(db, user_id, "payment", "Payment received", f"We received your payment for order {number}.",
               {"order_id": order_id, "payment_id": payment_id})
    else:
        create(db, user_id, "payment", "Payment failed", f"Your payment for order {number} did not go through. You can try again.",
               {"order_id": order_id, "payment_id": payment_id})


@_safe
def _on_shipment(db, order_id, user_id, order_number, status, **_):
    text = _DELIVERY_TEXT.get(status)
    if text:
        create(db, user_id, "delivery", text[0], text[1].format(n=order_number),
               {"order_id": order_id, "order_number": order_number, "status": status})


@_safe
def _on_return_requested(db, return_id, user_id, order_id, **_):
    number = db.scalar(select(ReturnRequest.return_number).where(ReturnRequest.id == return_id))
    create(db, user_id, "return", "Return request received", f"We received your return request {number}.",
           {"return_id": return_id, "order_id": order_id})


@_safe
def _on_return_status(db, return_id, user_id, status, **_):
    text = _RETURN_TEXT.get(status)
    if text:
        number = db.scalar(select(ReturnRequest.return_number).where(ReturnRequest.id == return_id))
        create(db, user_id, "return", text[0], text[1].format(r=number), {"return_id": return_id, "status": status})


def register_event_handlers(session_factory=None) -> None:
    """Subscribe the notification handlers. Pass a session factory (e.g. SessionLocal) or leave None to use get_db."""
    global _session_factory
    _session_factory = session_factory
    events.subscribe("order.placed", _on_order_placed)
    events.subscribe("order.status_changed", _on_order_status)
    events.subscribe("payment.paid", lambda **kw: _on_payment(_paid=True, **kw))
    events.subscribe("payment.failed", lambda **kw: _on_payment(_paid=False, **kw))
    events.subscribe("shipment.status_changed", _on_shipment)
    events.subscribe("return.requested", _on_return_requested)
    events.subscribe("return.status_changed", _on_return_status)
