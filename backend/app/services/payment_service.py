import logging
import os
import secrets
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.order import Order
from app.models.payment import Payment, PaymentMethod, PaymentWebhookEvent, Refund
from app.schemas.orders import PaymentMethodUpdate, RefundCreate
from app.services import events, order_service, payment_providers
from app.services.pricing import money

logger = logging.getLogger(__name__)

DEFAULT_METHODS = [
    ("cod", "Cash on Delivery", "Pay in cash when your order arrives.", None, 1),
    ("bank_transfer", "Bank Transfer", "Pay by bank transfer, then submit your transfer reference.",
     "Bank details have not been configured yet. An admin can set them via PATCH /payments/methods/bank_transfer.", 2),
    ("online", "Online Payment", "Pay securely online.", None, 3),
]
OPEN_STATUSES = ("pending", "awaiting_confirmation")


def currency() -> str:
    return os.getenv("CURRENCY", "USD").upper()[:3]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def online_available() -> bool:
    provider = payment_providers.get_provider()
    return provider is not None and provider.is_configured()


# ---------------- methods ----------------
def ensure_default_methods(db: Session) -> None:
    existing = set(db.scalars(select(PaymentMethod.code)))
    missing = [m for m in DEFAULT_METHODS if m[0] not in existing]
    for code, name, desc, instr, order in missing:
        db.add(PaymentMethod(code=code, name=name, description=desc, instructions=instr, sort_order=order))
    if missing:
        db.commit()


def list_methods(db: Session, only_available: bool = True) -> list[PaymentMethod]:
    ensure_default_methods(db)
    rows = list(db.scalars(select(PaymentMethod).order_by(PaymentMethod.sort_order)))
    if only_available:
        rows = [m for m in rows if m.is_active and (m.code != "online" or online_available())]
    return rows


def get_available_method(db: Session, code: str) -> PaymentMethod:
    method = next((m for m in list_methods(db) if m.code == code), None)
    if method is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Payment method '{code}' is not available")
    return method


def update_method(db: Session, code: str, data: PaymentMethodUpdate) -> PaymentMethod:
    ensure_default_methods(db)
    method = db.scalar(select(PaymentMethod).where(PaymentMethod.code == code))
    if method is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment method not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(method, k, v)
    db.commit()
    return method


# ---------------- payments ----------------
def new_payment(order: Order, method_code: str) -> Payment:
    provider = payment_providers.get_provider() if method_code == "online" else None
    return Payment(order=order, user_id=order.user_id, method_code=method_code,
                   provider=provider.name if provider else None, amount=order.total, currency=order.currency,
                   status="pending", reference=f"PAY-{secrets.token_hex(6).upper()}")


def start_online_session(db: Session, payment: Payment, order: Order) -> Payment:
    provider = payment_providers.get_provider(payment.provider)
    if provider is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Payment provider is not available")
    session = provider.create_session(payment, order)
    payment.provider_reference = session.provider_reference
    payment.checkout_url = session.checkout_url
    db.commit()
    return payment


def _load_payment(db: Session, payment_id: int, user_id=None) -> Payment:
    stmt = select(Payment).where(Payment.id == payment_id).options(selectinload(Payment.order))
    if user_id is not None:
        stmt = stmt.where(Payment.user_id == user_id)
    payment = db.scalar(stmt)
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")
    return payment


def get_payment(db: Session, payment_id: int, user_id=None) -> Payment:
    return _load_payment(db, payment_id, user_id)


def list_payments(db: Session, user_id, page: int, page_size: int, admin: bool = False,
                  status_filter: str | None = None, method: str | None = None):
    conds = []
    if not admin:
        conds.append(Payment.user_id == user_id)
    if status_filter:
        conds.append(Payment.status == status_filter)
    if method:
        conds.append(Payment.method_code == method)
    total = db.scalar(select(func.count(Payment.id)).where(*conds)) or 0
    rows = db.scalars(select(Payment).where(*conds).order_by(Payment.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return rows, total


def mark_paid(db: Session, payment: Payment, actor_id=None, note: str = "Payment received") -> None:
    if payment.status == "paid":
        return
    payment.status = "paid"
    payment.paid_at = _utcnow()
    payment.failure_reason = None
    order = payment.order
    order.payment_status = "paid"
    if order.status == "pending":
        order_service.change_status(db, order, "confirmed", actor_id=actor_id, note=note)


def mark_failed(db: Session, payment: Payment, reason: str) -> None:
    if payment.status in ("paid", "refunded", "partially_refunded"):
        return
    payment.status = "failed"
    payment.failure_reason = reason[:255]
    payment.order.payment_status = "failed"


# ---------------- online: webhook ----------------
def handle_webhook(db: Session, provider_name: str, headers, raw_body: bytes) -> dict:
    provider = payment_providers.PROVIDERS.get(provider_name)
    if provider is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown payment provider")
    try:
        event = provider.parse_webhook(headers, raw_body)
    except payment_providers.ProviderNotConfigured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Webhook verification is not configured")
    except payment_providers.InvalidWebhook as exc:
        logger.warning("rejected %s webhook: %s", provider_name, exc)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid webhook")

    record = PaymentWebhookEvent(provider=provider_name, event_id=event.event_id, event_type=event.type,
                                 payload=event.payload)
    try:
        with db.begin_nested():
            db.add(record)
    except IntegrityError:
        return {"status": "duplicate"}

    payment = db.scalar(select(Payment).where(Payment.reference == event.reference).with_for_update()
                        .options(selectinload(Payment.order)))
    if payment is None or payment.provider != provider_name:
        record.outcome = "ignored: unknown reference"
        db.commit()
        return {"status": "ignored"}

    emitted = None
    if event.type == "payment.succeeded":
        if event.amount is None or money(event.amount) != money(payment.amount) or \
                (event.currency or "").upper() != payment.currency:
            record.outcome = "ignored: amount/currency mismatch"
            logger.error("webhook amount mismatch for %s", payment.reference)
        else:
            if event.provider_reference:
                payment.provider_reference = event.provider_reference
            already_paid = payment.status == "paid"
            mark_paid(db, payment, note="Online payment confirmed")
            record.outcome = "paid"
            emitted = None if already_paid else ("payment.paid", payment)
    elif event.type == "payment.failed":
        was_open = payment.status in OPEN_STATUSES
        mark_failed(db, payment, event.failure_reason or "Payment failed")
        record.outcome = "failed"
        emitted = ("payment.failed", payment) if was_open else None
    else:
        record.outcome = f"ignored: unsupported type {event.type}"
    db.commit()
    if emitted:
        events.emit(emitted[0], payment_id=emitted[1].id, order_id=emitted[1].order_id, user_id=emitted[1].user_id)
    return {"status": record.outcome}


def retry_online(db: Session, user_id, order_id: int) -> Payment:
    order = order_service.get_order(db, order_id, user_id=user_id)
    if order.payment_method != "online":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only online payments can be retried")
    if order.status != "pending" or order.payment_status == "paid":
        raise HTTPException(status.HTTP_409_CONFLICT, "This order can no longer be paid")
    if any(p.status in OPEN_STATUSES for p in order.payments):
        raise HTTPException(status.HTTP_409_CONFLICT, "There is already a payment in progress for this order")
    get_available_method(db, "online")
    payment = new_payment(order, "online")
    order.payment_status = "pending"
    db.add(payment)
    db.flush()
    return start_online_session(db, payment, order)


# ---------------- bank transfer ----------------
def submit_bank_reference(db: Session, user_id, payment_id: int, reference: str) -> Payment:
    payment = _load_payment(db, payment_id, user_id)
    if payment.method_code != "bank_transfer":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This payment is not a bank transfer")
    if payment.status not in ("pending", "awaiting_confirmation", "failed"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot submit a reference for a {payment.status} payment")
    if payment.order.status == "cancelled":
        raise HTTPException(status.HTTP_409_CONFLICT, "This order was cancelled")
    payment.provider_reference = reference.strip()
    payment.status = "awaiting_confirmation"
    payment.failure_reason = None
    payment.order.payment_status = "awaiting_confirmation"
    db.commit()
    return payment


def admin_confirm(db: Session, payment_id: int, actor_id) -> Payment:
    payment = _load_payment(db, payment_id)
    if payment.method_code == "online":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Online payments are confirmed by the gateway webhook only")
    if payment.status not in OPEN_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot confirm a {payment.status} payment")
    if payment.order.status == "cancelled":
        raise HTTPException(status.HTTP_409_CONFLICT, "This order was cancelled")
    mark_paid(db, payment, actor_id=actor_id, note="Payment confirmed by admin")
    db.commit()
    events.emit("payment.paid", payment_id=payment.id, order_id=payment.order_id, user_id=payment.user_id)
    return payment


def admin_reject(db: Session, payment_id: int, reason: str) -> Payment:
    payment = _load_payment(db, payment_id)
    if payment.status not in OPEN_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot reject a {payment.status} payment")
    mark_failed(db, payment, reason)
    db.commit()
    events.emit("payment.failed", payment_id=payment.id, order_id=payment.order_id, user_id=payment.user_id)
    return payment


# ---------------- refunds ----------------
def _refunded_total(payment: Payment, statuses=("completed",)) -> Decimal:
    return sum((r.amount for r in payment.refunds if r.status in statuses), Decimal("0"))


def create_refund(db: Session, payment_id: int, data: RefundCreate, actor_id) -> Refund:
    # Serialize balance checks for this payment so concurrent refunds cannot
    # both spend the same refundable balance. The row lock is held to commit.
    payment = db.scalar(
        select(Payment).where(Payment.id == payment_id).with_for_update()
        .options(selectinload(Payment.order), selectinload(Payment.refunds))
    )
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")
    if payment.status not in ("paid", "partially_refunded"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Only paid payments can be refunded")
    remaining = money(payment.amount) - _refunded_total(payment, ("completed", "pending"))
    if money(data.amount) > remaining:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Refund exceeds the refundable balance ({remaining})")
    refund = Refund(payment_id=payment.id, order_id=payment.order_id, amount=money(data.amount), reason=data.reason,
                    status="pending", created_by=actor_id)
    db.add(refund)
    db.commit()
    return refund


def complete_refund(db: Session, refund_id: int, provider_reference: str | None) -> Refund:
    payment_id = db.scalar(select(Refund.payment_id).where(Refund.id == refund_id))
    if payment_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Refund not found")
    # Always lock the payment before the refund row; create_refund uses the same
    # lock order, so competing completions see a consistent aggregate balance.
    payment = db.scalar(
        select(Payment).where(Payment.id == payment_id).with_for_update()
        .options(selectinload(Payment.refunds), selectinload(Payment.order))
        .execution_options(populate_existing=True)
    )
    refund = db.scalar(
        select(Refund).where(Refund.id == refund_id).with_for_update()
        .execution_options(populate_existing=True)
    )
    if refund is None or payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Refund not found")
    if refund.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Refund is already {refund.status}")
    refund.status = "completed"
    refund.completed_at = _utcnow()
    refund.provider_reference = provider_reference
    full = _refunded_total(payment) >= money(payment.amount)
    payment.status = "refunded" if full else "partially_refunded"
    payment.order.payment_status = payment.status
    db.commit()
    return refund


def list_refunds(db: Session, payment_id: int) -> list[Refund]:
    _load_payment(db, payment_id)
    return list(db.scalars(select(Refund).where(Refund.payment_id == payment_id).order_by(Refund.id)))
