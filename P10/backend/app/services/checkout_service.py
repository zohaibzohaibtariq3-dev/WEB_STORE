import secrets
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.cart import Cart
from app.models.order import Order, OrderItem, OrderStatusHistory
from app.schemas.orders import CheckoutSummaryOut, PlaceOrderIn
from app.services import (address_service, cart_service, events, order_service, payment_service, pricing, promo_service,
                          shipping_service)


def _country_name(db: Session, country_id) -> str | None:
    try:
        with db.begin_nested():
            return db.execute(text("SELECT name FROM countries WHERE id = :cid"), {"cid": country_id}).scalar()
    except Exception:  # noqa: BLE001 - the countries table may not have a `name` column
        return None


def _address_snapshot(db: Session, addr) -> dict:
    return {"first_name": addr.first_name, "last_name": addr.last_name, "company_name": addr.company_name,
            "street_address": addr.street_address, "apartment": addr.apartment, "city": addr.city,
            "country_id": addr.country_id if isinstance(addr.country_id, int) else str(addr.country_id),
            "country_name": _country_name(db, addr.country_id), "postal_code": addr.postal_code, "phone": addr.phone}


def _resolve_address(db: Session, user_id, address_id: int | None):
    if address_id is not None:
        return address_service.get_address(db, user_id, address_id)
    return next((a for a in address_service.list_addresses(db, user_id) if a.is_default), None)


def _cart_issues(cart) -> list[str]:
    issues = []
    for it in cart.items:
        p, v = it.product, it.variant
        label = p.name + (f" ({v.color.name}/{v.size.name})" if v else "")
        avail = v.stock_quantity if v else p.stock_quantity
        if p.status != "active":
            issues.append(f"{label} is no longer available")
        elif avail <= 0:
            issues.append(f"{label} is out of stock")
        elif it.quantity > avail:
            issues.append(f"{label}: only {avail} left in stock")
    return issues


def summary(db: Session, user_id, address_id: int | None, shipping_code: str | None = None) -> CheckoutSummaryOut:
    cart = cart_service.get_cart(db, user_id)
    selected = shipping_service.choose(db, shipping_code)
    cart_out = cart_service.build_cart_out(db, user_id, cart, selected.code)
    address = _resolve_address(db, user_id, address_id)
    issues = _cart_issues(cart) if cart else []
    if not cart or not cart.items:
        issues.append("Your cart is empty")
    if address is None:
        issues.append("Please add or select a shipping address")
    if cart_out.promo and not cart_out.promo.valid:
        issues.append(f"Promo code {cart_out.promo.code}: {cart_out.promo.message}")
    goods_after_discounts = cart_out.total - cart_out.delivery_fee
    shipping_options = [shipping_service.to_option_out(o, goods_after_discounts) for o in shipping_service.active_options(db)]
    return CheckoutSummaryOut(cart=cart_out, address=address, payment_methods=payment_service.list_methods(db),
                              shipping_methods=shipping_options, selected_shipping_method=selected.code,
                              ready=not issues, issues=issues)


def _new_order_number(db: Session) -> str:
    for _ in range(5):
        number = f"AFR-{datetime.now(timezone.utc):%y%m%d}-{secrets.token_hex(3).upper()}"
        if db.scalar(select(Order.id).where(Order.order_number == number)) is None:
            return number
    raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not generate an order number")


def _existing_for_key(db: Session, user_id, key: str | None) -> Order | None:
    if not key:
        return None
    return db.scalar(select(Order).where(Order.user_id == user_id, Order.idempotency_key == key))


def place_order(db: Session, user_id, data: PlaceOrderIn, idempotency_key: str | None) -> tuple[Order, bool]:
    """Returns (order, created). Everything below the cart lock is one transaction."""
    existing = _existing_for_key(db, user_id, idempotency_key)
    if existing is not None:
        return order_service.get_order(db, existing.id, user_id), False

    cart = cart_service.get_cart(db, user_id)
    if cart is None or not cart.items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Your cart is empty")
    db.execute(select(Cart.id).where(Cart.id == cart.id).with_for_update())  # serialize this user's checkouts

    address = _resolve_address(db, user_id, data.address_id)
    if address is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please add or select a shipping address")
    payment_service.get_available_method(db, data.payment_method)
    shipping = shipping_service.choose(db, data.shipping_method)

    issues = _cart_issues(cart)
    if issues:
        raise HTTPException(status.HTTP_409_CONFLICT, {"message": "Some items in your cart need attention", "issues": issues})

    lines = [(i.product.price, i.product.final_price, i.quantity) for i in cart.items]
    base = pricing.base_totals(lines)
    promo, promo_discount = cart.promo_code, pricing.money(0)
    if promo is not None:
        error = promo_service.check(db, promo, user_id, base.merchandise_total)
        if error:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Promo code {promo.code}: {error}")
        promo_discount = promo_service.discount_for(promo, base.merchandise_total)
    totals = pricing.finalize(base, promo_discount, lambda amount: shipping_service.fee_for(shipping, amount))

    try:
        order = Order(order_number=_new_order_number(db), user_id=user_id, idempotency_key=idempotency_key or None,
                      status="pending", payment_method=data.payment_method, payment_status="pending",
                      subtotal=totals.subtotal, product_discount=totals.product_discount,
                      promo_discount=totals.promo_discount, discount_total=totals.discount_total,
                      delivery_fee=totals.delivery_fee, total=totals.total, currency=payment_service.currency(),
                      promo_code_id=promo.id if promo else None, promo_code=promo.code if promo else None,
                      shipping_address=_address_snapshot(db, address), notes=data.notes)
        for it in cart.items:
            p, v = it.product, it.variant
            if not order_service.reserve_stock(db, p.id, v.id if v else None, it.quantity):
                raise HTTPException(status.HTTP_409_CONFLICT, {
                    "message": "Some items in your cart need attention",
                    "issues": [f"{p.name} just sold out or has less stock than requested"]})
            order.items.append(OrderItem(
                product_id=p.id, variant_id=v.id if v else None, product_name=p.name,
                sku=(v.sku if v and v.sku else p.sku), color=v.color.name if v else None, size=v.size.name if v else None,
                image_url=p.primary_image_url, original_price=pricing.money(p.price), unit_price=pricing.money(p.final_price),
                quantity=it.quantity, line_total=pricing.money(p.final_price * it.quantity)))
        order.status_history.append(OrderStatusHistory(from_status=None, to_status="pending", note="Order placed",
                                                       changed_by=user_id))
        db.add(order)
        db.flush()
        if promo is not None:
            promo_service.record_usage(db, promo, user_id, order.id, promo_discount)
        payment = payment_service.new_payment(order, data.payment_method)
        db.add(payment)
        db.add(shipping_service.new_shipment(order, shipping, totals.delivery_fee))
        cart.items.clear()
        cart.promo_code_id = None
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _existing_for_key(db, user_id, idempotency_key)
        if existing is not None:  # concurrent duplicate submit with the same key
            return order_service.get_order(db, existing.id, user_id), False
        raise HTTPException(status.HTTP_409_CONFLICT, "Could not place the order, please try again")
    except Exception:
        db.rollback()
        raise

    if data.payment_method == "online":
        try:
            payment_service.start_online_session(db, payment, order)
        except Exception:  # noqa: BLE001 - order exists; customer can retry via /payments/orders/{id}/retry
            db.rollback()
    events.emit("order.placed", order_id=order.id, user_id=user_id, order_number=order.order_number)
    return order_service.get_order(db, order.id, user_id), True
