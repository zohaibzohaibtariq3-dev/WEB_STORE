import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.order import Order
from app.models.shipping import Shipment, ShipmentTracking, ShippingMethod, TERMINAL_SHIPMENT_STATUSES
from app.schemas.shipping import (ShippingMethodCreate, ShippingMethodUpdate, ShippingOptionOut, ShipmentUpdate,
                                  TrackingEventIn)
from app.services import couriers, events, order_service, pricing


@dataclass(frozen=True)
class ShippingOption:
    code: str
    name: str
    description: str | None
    base_fee: Decimal
    free_threshold: Decimal | None
    min_days: int
    max_days: int
    is_default: bool


def _virtual_default() -> ShippingOption:
    """Used while no shipping methods exist in the database (keeps Phase 5/6 behaviour via env vars)."""
    return ShippingOption("standard", "Standard Delivery", "Standard delivery", pricing.money(os.getenv("DELIVERY_FEE", "15.00")),
                          pricing.money(os.getenv("FREE_DELIVERY_THRESHOLD", "200.00")), 3, 7, True)


def _opt(m: ShippingMethod) -> ShippingOption:
    return ShippingOption(m.code, m.name, m.description, m.base_fee, m.free_threshold, m.min_days, m.max_days, m.is_default)


def active_options(db: Session) -> list[ShippingOption]:
    rows = list(db.scalars(select(ShippingMethod).order_by(ShippingMethod.sort_order, ShippingMethod.id)))
    if not rows:
        return [_virtual_default()]
    return [_opt(r) for r in rows if r.is_active]


def choose(db: Session, code: str | None = None) -> ShippingOption:
    options = active_options(db)
    if code:
        opt = next((o for o in options if o.code == code), None)
        if opt is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Shipping method '{code}' is not available")
        return opt
    if not options:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No shipping method is currently available")
    return next((o for o in options if o.is_default), options[0])


def fee_for(opt: ShippingOption, goods_total: Decimal) -> Decimal:
    if goods_total <= 0:
        return pricing.ZERO
    if opt.free_threshold is not None and goods_total >= opt.free_threshold:
        return pricing.ZERO
    return pricing.money(opt.base_fee)


def fee_fn(db: Session, code: str | None = None):
    """Callable for pricing.finalize(). Falls back to 0 when no method is available (checkout will refuse)."""
    try:
        opt = choose(db, code)
    except HTTPException:
        return lambda amount: pricing.ZERO
    return lambda amount: fee_for(opt, amount)


def to_option_out(opt: ShippingOption, goods_total: Decimal | None = None) -> ShippingOptionOut:
    return ShippingOptionOut(code=opt.code, name=opt.name, description=opt.description, base_fee=opt.base_fee,
                             free_threshold=opt.free_threshold, estimated_days_min=opt.min_days,
                             estimated_days_max=opt.max_days, is_default=opt.is_default,
                             fee=fee_for(opt, goods_total) if goods_total is not None else None)


# ---------------- admin: methods ----------------
def _commit(db: Session, msg: str):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, msg)


def list_method_rows(db: Session) -> list[ShippingMethod]:
    return list(db.scalars(select(ShippingMethod).order_by(ShippingMethod.sort_order, ShippingMethod.id)))


def _get_method(db: Session, method_id: int) -> ShippingMethod:
    m = db.get(ShippingMethod, method_id)
    if m is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Shipping method not found")
    return m


def _unset_default(db: Session, except_id: int | None):
    stmt = update(ShippingMethod).where(ShippingMethod.is_default.is_(True))
    if except_id is not None:
        stmt = stmt.where(ShippingMethod.id != except_id)
    db.execute(stmt.values(is_default=False))


def create_method(db: Session, data: ShippingMethodCreate) -> ShippingMethod:
    if db.scalar(select(ShippingMethod.id).where(ShippingMethod.code == data.code)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Shipping method code already exists")
    is_first = not db.scalar(select(ShippingMethod.id).limit(1))
    method = ShippingMethod(**{**data.model_dump(), "is_default": data.is_default or is_first})
    if method.is_default:
        _unset_default(db, None)
    db.add(method)
    _commit(db, "Shipping method code already exists")
    db.refresh(method)
    return method


def update_method(db: Session, method_id: int, data: ShippingMethodUpdate) -> ShippingMethod:
    method = _get_method(db, method_id)
    changes = data.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(method, k, v)
    if method.max_days < method.min_days:
        db.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "max_days must be >= min_days")
    if changes.get("is_default") is True:
        _unset_default(db, method.id)
        method.is_active = True
    db.commit()
    db.refresh(method)
    return method


def delete_method(db: Session, method_id: int) -> None:
    method = _get_method(db, method_id)
    if method.is_default and db.scalar(select(ShippingMethod.id).where(ShippingMethod.id != method.id).limit(1)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Make another method the default before deleting this one")
    db.delete(method)  # shipments keep their own snapshot, so history is unaffected
    db.commit()


# ---------------- shipments ----------------
def new_shipment(order: Order, opt: ShippingOption, fee: Decimal) -> Shipment:
    eta = datetime.now(timezone.utc).date() + timedelta(days=opt.max_days)
    return Shipment(order=order, method_code=opt.code, method_name=opt.name, shipping_fee=fee, status="pending",
                    estimated_delivery_date=eta)


def _load_shipment(db: Session, order_id: int) -> Shipment | None:
    return db.scalar(select(Shipment).where(Shipment.order_id == order_id)
                     .options(selectinload(Shipment.events), selectinload(Shipment.order)))


def get_or_create_for_order(db: Session, order: Order) -> Shipment:
    """Orders placed before Phase 7 have no shipment yet; create one from the order's own snapshot."""
    shipment = _load_shipment(db, order.id)
    if shipment is None:
        shipment = Shipment(order_id=order.id, method_code="standard", method_name="Standard Delivery",
                            shipping_fee=order.delivery_fee, status="pending")
        db.add(shipment)
        db.flush()
        shipment = _load_shipment(db, order.id)
    return shipment


def to_delivery(shipment: Shipment) -> dict:
    order = shipment.order
    effective = "cancelled" if order.status == "cancelled" else shipment.status
    return {"shipment_id": shipment.id, "order_id": order.id, "order_number": order.order_number,
            "order_status": order.status, "status": effective, "method_code": shipment.method_code,
            "method_name": shipment.method_name, "shipping_fee": shipment.shipping_fee,
            "courier_name": shipment.courier_name, "tracking_number": shipment.tracking_number,
            "tracking_url": couriers.tracking_url(shipment.courier_name, shipment.tracking_number),
            "estimated_delivery_date": shipment.estimated_delivery_date, "shipped_at": shipment.shipped_at,
            "delivered_at": shipment.delivered_at, "events": shipment.events}


def customer_delivery(db: Session, user_id, order_id: int) -> dict:
    order = order_service.get_order(db, order_id, user_id=user_id)
    shipment = _load_shipment(db, order.id)
    if shipment is None:  # order placed before shipments existed: nothing saved, show a pending placeholder
        return {"shipment_id": 0, "order_id": order.id, "order_number": order.order_number,
                "order_status": order.status, "status": "cancelled" if order.status == "cancelled" else "pending",
                "method_code": "standard", "method_name": "Standard Delivery", "shipping_fee": order.delivery_fee,
                "courier_name": None, "tracking_number": None, "tracking_url": None, "estimated_delivery_date": None,
                "shipped_at": None, "delivered_at": None, "events": []}
    return to_delivery(shipment)


def customer_by_tracking(db: Session, user_id, tracking_number: str) -> dict:
    shipment = db.scalar(select(Shipment).join(Order, Order.id == Shipment.order_id)
                         .where(Shipment.tracking_number == tracking_number, Order.user_id == user_id)
                         .options(selectinload(Shipment.events), selectinload(Shipment.order)))
    if shipment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Shipment not found")
    return to_delivery(shipment)


def admin_get(db: Session, order_id: int) -> dict:
    order = order_service.get_order(db, order_id)
    shipment = get_or_create_for_order(db, order)
    db.commit()
    return to_delivery(shipment)


def admin_update(db: Session, order_id: int, data: ShipmentUpdate) -> dict:
    order = order_service.get_order(db, order_id)
    shipment = get_or_create_for_order(db, order)
    if shipment.status in TERMINAL_SHIPMENT_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Shipment is already {shipment.status}")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(shipment, k, v)
    db.commit()
    return to_delivery(_load_shipment(db, order_id))


def list_shipments(db: Session, page: int, page_size: int, status_filter: str | None, q: str | None):
    from sqlalchemy import func
    conds = []
    if status_filter:
        conds.append(Shipment.status == status_filter)
    if q:
        conds.append(Shipment.tracking_number.ilike(f"%{q.strip()}%"))
    total = db.scalar(select(func.count(Shipment.id)).where(*conds)) or 0
    rows = db.scalars(select(Shipment).where(*conds).order_by(Shipment.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return rows, total


# Shipment status -> furthest order status it implies
_ORDER_TARGET = {"processing": "processing", "shipped": "shipped", "in_transit": "shipped",
                 "out_for_delivery": "shipped", "delivered": "delivered"}
_FORWARD = ["confirmed", "processing", "shipped", "delivered"]


def _sync_order(db: Session, order: Order, shipment_status: str, actor_id, note: str) -> None:
    if order.status == "cancelled":
        raise HTTPException(status.HTTP_409_CONFLICT, "This order was cancelled; its shipment cannot be updated")
    if shipment_status == "returned_to_sender":
        if order.status == "shipped":
            order_service.change_status(db, order, "returned", actor_id=actor_id, note=note)
        return
    target = _ORDER_TARGET.get(shipment_status)
    if target is None:
        return
    if order.status == "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Confirm the order (payment) before shipping it")
    if order.status not in _FORWARD:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Order is '{order.status}' and cannot be shipped")
    while _FORWARD.index(order.status) < _FORWARD.index(target):
        nxt = _FORWARD[_FORWARD.index(order.status) + 1]
        order_service.change_status(db, order, nxt, actor_id=actor_id, note=note)


def add_event(db: Session, order_id: int, data: TrackingEventIn, actor_id) -> dict:
    order = order_service.get_order(db, order_id)
    shipment = get_or_create_for_order(db, order)
    if shipment.status in TERMINAL_SHIPMENT_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Shipment is already {shipment.status}")
    if data.status == "pending":
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Use a status that moves the delivery forward")
    previous_order_status = order.status
    _sync_order(db, order, data.status, actor_id, f"Shipment: {data.status.replace('_', ' ')}")
    now = datetime.now(timezone.utc)
    shipment.status = data.status
    if data.status in ("shipped", "in_transit", "out_for_delivery") and shipment.shipped_at is None:
        shipment.shipped_at = data.occurred_at or now
    if data.status == "delivered":
        shipment.delivered_at = data.occurred_at or now
    shipment.events.append(ShipmentTracking(status=data.status, location=data.location, description=data.description,
                                            occurred_at=data.occurred_at or now, created_by=actor_id))
    db.commit()
    events.emit("shipment.status_changed", order_id=order.id, user_id=order.user_id, order_number=order.order_number,
                status=data.status)
    if order.status != previous_order_status:
        events.emit("order.status_changed", order_id=order.id, user_id=order.user_id, order_number=order.order_number,
                    from_status=previous_order_status, to_status=order.status)
    return to_delivery(_load_shipment(db, order_id))
