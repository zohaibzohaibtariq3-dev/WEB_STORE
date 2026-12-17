
"""Authenticated shopping cart and wishlist endpoints."""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.auth import User
from app.models.cart_wishlist import (
    Cart,
    CartItem,
    Wishlist,
    WishlistItem,
)

from app.models.catalog import Product, ProductVariant

from app.schemas.cart_wishlist import (
    CartItemAdd,
    CartItemUpdate,
    CartResponse,
    WishlistResponse,
    WishlistStatusResponse,
)


router = APIRouter(prefix="/me", tags=["Cart & Wishlist"])


# ---------------- CART HELPERS ----------------

def _cart(db: Session, user_id: int) -> Cart:

    cart = db.scalar(
        select(Cart)
        .options(
            selectinload(Cart.items).selectinload(CartItem.product),
            selectinload(Cart.items).selectinload(CartItem.color),
            selectinload(Cart.items).selectinload(CartItem.size),
        )
        .where(Cart.user_id == user_id)
    )

    if cart is None:

        cart = Cart(user_id=user_id)

        db.add(cart)
        db.commit()
        db.refresh(cart)

        cart = db.scalar(
            select(Cart)
            .options(
                selectinload(Cart.items).selectinload(CartItem.product),
                selectinload(Cart.items).selectinload(CartItem.color),
                selectinload(Cart.items).selectinload(CartItem.size),
            )
            .where(Cart.user_id == user_id)
        )

    return cart


def _cart_payload(cart: Cart) -> dict:

    items = []
    subtotal = Decimal("0.00")
    count = 0

    for item in cart.items:

        unit = (
            item.variant.price_override
            if item.variant and item.variant.price_override
            else (item.product.discounted_price or item.product.price)
        )

        line = unit * item.quantity

        subtotal += line
        count += item.quantity

        items.append({
            "id": item.id,
            "product_id": item.product_id,
            "variant_id": item.variant_id,
            "color": item.color,
            "size": item.size,
            "quantity": item.quantity,
            "unit_price": unit,
            "line_total": line,
            "product": item.product,
        })

    return {
        "id": cart.id,
        "items": items,
        "promo_code": cart.promo_code.code if cart.promo_code else None,
        "subtotal": subtotal,
        "discount_amount": Decimal("0.00"),
        "delivery_fee": Decimal("0.00"),
        "total": subtotal,
        "total_items": count,
    }


# ---------------- CART APIs ----------------

@router.get("/cart", response_model=CartResponse)
def get_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cart = _cart(db, user.id)

    return _cart_payload(cart)


@router.post("/cart/items", response_model=CartResponse, status_code=201)
def add_cart_item(
    data: CartItemAdd,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    product = db.get(Product, data.product_id)

    if not product or product.status != "active":
        raise HTTPException(404, "Product unavailable")

    stock = product.stock_quantity

    if data.variant_id:

        variant = db.get(ProductVariant, data.variant_id)

        if (
            not variant
            or variant.product_id != product.id
            or not variant.is_active
        ):
            raise HTTPException(404, "Product variant not found")

        stock = variant.stock_quantity

    if stock < data.quantity:
        raise HTTPException(409, "Insufficient stock")

    cart = _cart(db, user.id)

    stmt = select(CartItem).where(
        CartItem.cart_id == cart.id,
        CartItem.product_id == product.id,
        CartItem.variant_id == data.variant_id,
        CartItem.color_id == data.color_id,
        CartItem.size_id == data.size_id,
    )

    item = db.scalar(stmt)

    if item:

        if item.quantity + data.quantity > stock:
            raise HTTPException(
                409,
                "Requested quantity exceeds stock"
            )

        item.quantity += data.quantity

    else:

        db.add(
            CartItem(
                cart_id=cart.id,
                **data.model_dump()
            )
        )

    db.commit()

    return _cart_payload(_cart(db, user.id))


@router.patch("/cart/items/{item_id}", response_model=CartResponse)
def update_cart_item(
    item_id: int,
    data: CartItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    cart = _cart(db, user.id)

    item = next(
        (x for x in cart.items if x.id == item_id),
        None
    )

    if not item:
        raise HTTPException(404, "Cart item not found")

    stock = (
        item.variant.stock_quantity
        if item.variant
        else item.product.stock_quantity
    )

    if data.quantity > stock:
        raise HTTPException(409, "Insufficient stock")

    item.quantity = data.quantity

    db.commit()

    return _cart_payload(_cart(db, user.id))


@router.delete("/cart/items/{item_id}", response_model=CartResponse)
def remove_cart_item(
    item_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    cart = _cart(db, user.id)

    item = next(
        (x for x in cart.items if x.id == item_id),
        None
    )

    if not item:
        raise HTTPException(404, "Cart item not found")

    db.delete(item)
    db.commit()

    return _cart_payload(_cart(db, user.id))


@router.delete("/cart", status_code=204)
def clear_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    cart = _cart(db, user.id)

    for item in list(cart.items):
        db.delete(item)

    db.commit()

    return None


# ---------------- WISHLIST HELPERS ----------------

def _wishlist(db: Session, user_id: int) -> Wishlist:

    obj = db.scalar(
        select(Wishlist)
        .options(
            selectinload(Wishlist.items)
            .selectinload(WishlistItem.product)
        )
        .where(Wishlist.user_id == user_id)
    )

    if obj is None:

        obj = Wishlist(user_id=user_id)

        db.add(obj)
        db.commit()

        obj = db.scalar(
            select(Wishlist)
            .options(
                selectinload(Wishlist.items)
                .selectinload(WishlistItem.product)
            )
            .where(Wishlist.user_id == user_id)
        )

    return obj


# ---------------- WISHLIST APIs ----------------

@router.get("/wishlist", response_model=WishlistResponse)
def get_wishlist(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    obj = _wishlist(db, user.id)

    return {
        "items": [
            {
                "id": x.id,
                "product_id": x.product_id,
                "product": x.product,
                "created_at": x.created_at,
            }
            for x in obj.items
        ],
        "total_items": len(obj.items),
        "is_empty": not obj.items,
    }


@router.post(
    "/wishlist/{product_id}",
    response_model=WishlistStatusResponse,
    status_code=201,
)
def add_wishlist(
    product_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    if not db.get(Product, product_id):
        raise HTTPException(404, "Product not found")

    obj = _wishlist(db, user.id)

    if not any(x.product_id == product_id for x in obj.items):

        db.add(
            WishlistItem(
                wishlist_id=obj.id,
                product_id=product_id,
            )
        )

        db.commit()

    return {
        "product_id": product_id,
        "is_wishlisted": True,
    }


@router.delete(
    "/wishlist/{product_id}",
    response_model=WishlistStatusResponse,
)
def remove_wishlist(
    product_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    obj = _wishlist(db, user.id)

    item = next(
        (x for x in obj.items if x.product_id == product_id),
        None
    )

    if item:
        db.delete(item)
        db.commit()

    return {
        "product_id": product_id,
        "is_wishlisted": False,
    }
