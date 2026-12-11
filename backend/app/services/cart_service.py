import os
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.cart import Cart, CartItem
from app.models.catalog import Product, ProductVariant
from app.schemas.shopping import CartItemOut, CartOut, CartPromoOut
from app.services import pricing, promo_service, shipping_service

MAX_QTY_PER_LINE = int(os.getenv("MAX_CART_QTY_PER_ITEM", "10"))

_LOAD = (
    selectinload(Cart.items).selectinload(CartItem.product).selectinload(Product.images),
    selectinload(Cart.items).selectinload(CartItem.variant).selectinload(ProductVariant.color),
    selectinload(Cart.items).selectinload(CartItem.variant).selectinload(ProductVariant.size),
    selectinload(Cart.promo_code),
)


def get_cart(db: Session, user_id, create: bool = False) -> Cart | None:
    cart = db.scalar(select(Cart).where(Cart.user_id == user_id).options(*_LOAD))
    if cart is None and create:
        try:
            with db.begin_nested():
                db.add(Cart(user_id=user_id))
        except IntegrityError:  # concurrent first request created it
            pass
        cart = db.scalar(select(Cart).where(Cart.user_id == user_id).options(*_LOAD))
    return cart


def _available(item_product: Product, variant: ProductVariant | None) -> int:
    return variant.stock_quantity if variant is not None else item_product.stock_quantity


def _line_issue(item: CartItem, available: int) -> str | None:
    if item.product.status != "active":
        return "This product is no longer available"
    if available <= 0:
        return "Out of stock"
    if item.quantity > available:
        return f"Only {available} left in stock"
    return None


def build_cart_out(db: Session, user_id, cart: Cart | None, shipping_code: str | None = None) -> CartOut:
    fee_fn = shipping_service.fee_fn(db, shipping_code)
    if cart is None or not cart.items:
        t = pricing.finalize(pricing.base_totals([]), pricing.ZERO, fee_fn)
        return CartOut(id=cart.id if cart else None, items=[], item_count=0, subtotal=t.subtotal,
                       product_discount=t.product_discount, promo_discount=t.promo_discount,
                       discount_total=t.discount_total, delivery_fee=t.delivery_fee, total=t.total)
    out_items, lines, has_issues = [], [], False
    for it in cart.items:
        p, v = it.product, it.variant
        avail = _available(p, v)
        issue = _line_issue(it, avail)
        has_issues = has_issues or issue is not None
        unit = p.final_price
        lines.append((p.price, unit, it.quantity))
        out_items.append(CartItemOut(
            id=it.id, product_id=p.id, variant_id=it.variant_id, product_name=p.name, slug=p.slug,
            image_url=p.primary_image_url, color=v.color.name if v else None, size=v.size.name if v else None,
            quantity=it.quantity, original_price=pricing.money(p.price), unit_price=pricing.money(unit),
            line_total=pricing.money(unit * it.quantity), available_stock=max(avail, 0), in_stock=avail > 0,
            issue=issue))
    base = pricing.base_totals(lines)
    promo_discount, promo_error = promo_service.evaluate(db, cart.promo_code, user_id, base.merchandise_total)
    t = pricing.finalize(base, promo_discount, fee_fn)
    promo_out = None
    if cart.promo_code is not None:
        promo_out = CartPromoOut(code=cart.promo_code.code, discount_type=cart.promo_code.discount_type,
                                 discount_amount=t.promo_discount, valid=promo_error is None, message=promo_error)
    return CartOut(id=cart.id, items=out_items, item_count=t.item_count, subtotal=t.subtotal,
                   product_discount=t.product_discount, promo_discount=t.promo_discount,
                   discount_total=t.discount_total, delivery_fee=t.delivery_fee, total=t.total,
                   promo=promo_out, has_issues=has_issues)


def view_cart(db: Session, user_id) -> CartOut:
    return build_cart_out(db, user_id, get_cart(db, user_id))


def _commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Cart was modified concurrently, please retry")


def _check_qty(qty: int, available: int) -> None:
    if available <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This item is out of stock")
    if qty > available:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Only {available} left in stock")
    if qty > MAX_QTY_PER_LINE:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"You can add at most {MAX_QTY_PER_LINE} of the same item")


def add_item(db: Session, user_id, product_id: int, quantity: int, color_id: int | None, size_id: int | None,
             commit: bool = True) -> CartOut:
    product = db.get(Product, product_id)
    if product is None or product.status != "active":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not available")
    variant = None
    if product.variants:
        if color_id is None or size_id is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Please select a color and a size")
        variant = next((v for v in product.variants if v.color_id == color_id and v.size_id == size_id), None)
        if variant is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "This color/size combination is not available")
    elif color_id is not None or size_id is not None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "This product has no color/size options")

    cart = get_cart(db, user_id, create=True)
    variant_id = variant.id if variant else None
    existing = next((i for i in cart.items if i.product_id == product.id and i.variant_id == variant_id), None)
    new_qty = (existing.quantity if existing else 0) + quantity
    _check_qty(new_qty, _available(product, variant))
    if existing:
        existing.quantity = new_qty
    else:
        cart.items.append(CartItem(product_id=product.id, variant_id=variant_id, quantity=new_qty))
    if commit:
        _commit(db)
        return view_cart(db, user_id)
    db.flush()
    return None


def _owned_item(db: Session, cart: Cart | None, item_id: int) -> CartItem:
    item = next((i for i in (cart.items if cart else []) if i.id == item_id), None)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cart item not found")
    return item


def update_item(db: Session, user_id, item_id: int, quantity: int) -> CartOut:
    cart = get_cart(db, user_id)
    item = _owned_item(db, cart, item_id)
    if item.product.status != "active":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This product is no longer available")
    _check_qty(quantity, _available(item.product, item.variant))
    item.quantity = quantity
    _commit(db)
    return view_cart(db, user_id)


def remove_item(db: Session, user_id, item_id: int) -> CartOut:
    cart = get_cart(db, user_id)
    item = _owned_item(db, cart, item_id)
    cart.items.remove(item)
    _commit(db)
    return view_cart(db, user_id)


def clear_cart(db: Session, user_id) -> CartOut:
    cart = get_cart(db, user_id)
    if cart is not None:
        cart.items.clear()
        cart.promo_code_id = None
        _commit(db)
    return view_cart(db, user_id)


def _merch_total(cart: Cart | None) -> Decimal:
    lines = [(i.product.price, i.product.final_price, i.quantity) for i in (cart.items if cart else [])]
    return pricing.base_totals(lines).merchandise_total


def preview_promo(db: Session, user_id, code: str):
    cart = get_cart(db, user_id)
    return promo_service.validate_code(db, code, user_id, _merch_total(cart))


def apply_promo(db: Session, user_id, code: str) -> CartOut:
    cart = get_cart(db, user_id)
    if cart is None or not cart.items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Your cart is empty")
    promo, _ = promo_service.validate_code(db, code, user_id, _merch_total(cart))
    cart.promo_code_id = promo.id
    cart.promo_code = promo
    _commit(db)
    return view_cart(db, user_id)


def remove_promo(db: Session, user_id) -> CartOut:
    cart = get_cart(db, user_id)
    if cart is not None and cart.promo_code_id is not None:
        cart.promo_code_id = None
        cart.promo_code = None
        _commit(db)
    return view_cart(db, user_id)
