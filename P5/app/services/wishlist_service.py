from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.cart import Wishlist, WishlistItem
from app.models.catalog import Product, ProductVariant
from app.schemas.shopping import CartOut, MoveToCart, WishlistItemOut, WishlistOut
from app.services import cart_service

_LOAD = (
    selectinload(Wishlist.items).selectinload(WishlistItem.product).selectinload(Product.images),
    selectinload(Wishlist.items).selectinload(WishlistItem.product).selectinload(Product.variants)
    .selectinload(ProductVariant.color),
    selectinload(Wishlist.items).selectinload(WishlistItem.product).selectinload(Product.variants)
    .selectinload(ProductVariant.size),
)


def _get(db: Session, user_id, create: bool = False) -> Wishlist | None:
    wl = db.scalar(select(Wishlist).where(Wishlist.user_id == user_id).options(*_LOAD))
    if wl is None and create:
        try:
            with db.begin_nested():
                db.add(Wishlist(user_id=user_id))
        except IntegrityError:
            pass
        wl = db.scalar(select(Wishlist).where(Wishlist.user_id == user_id).options(*_LOAD))
    return wl


def view(db: Session, user_id) -> WishlistOut:
    wl = _get(db, user_id)
    items = [i for i in (wl.items if wl else []) if i.product.status == "active"]
    if not items:
        return WishlistOut(items=[], count=0, message="Your wishlist is empty")
    return WishlistOut(items=[WishlistItemOut(product=i.product, added_at=i.created_at) for i in items],
                       count=len(items))


def add(db: Session, user_id, product_id: int) -> WishlistOut:
    product = db.get(Product, product_id)
    if product is None or product.status != "active":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not available")
    wl = _get(db, user_id, create=True)
    if not any(i.product_id == product_id for i in wl.items):  # idempotent
        wl.items.append(WishlistItem(product_id=product_id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return view(db, user_id)


def remove(db: Session, user_id, product_id: int) -> WishlistOut:
    wl = _get(db, user_id)
    item = next((i for i in (wl.items if wl else []) if i.product_id == product_id), None)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product is not in your wishlist")
    wl.items.remove(item)
    db.commit()
    return view(db, user_id)


def check(db: Session, user_id, product_id: int) -> bool:
    wl = _get(db, user_id)
    return any(i.product_id == product_id for i in (wl.items if wl else []))


def clear(db: Session, user_id) -> WishlistOut:
    wl = _get(db, user_id)
    if wl is not None:
        wl.items.clear()
        db.commit()
    return view(db, user_id)


def move_to_cart(db: Session, user_id, product_id: int, body: MoveToCart) -> CartOut:
    wl = _get(db, user_id)
    item = next((i for i in (wl.items if wl else []) if i.product_id == product_id), None)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product is not in your wishlist")
    try:
        cart_service.add_item(db, user_id, product_id, body.quantity, body.color_id, body.size_id, commit=False)
        wl.items.remove(item)
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Cart was modified concurrently, please retry")
    return cart_service.view_cart(db, user_id)
