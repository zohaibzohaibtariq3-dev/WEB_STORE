from fastapi import APIRouter, Depends, Body, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.shopping import CartOut, MoveToCart, WishlistAdd, WishlistCheck, WishlistOut
from app.services import wishlist_service as svc

router = APIRouter(prefix="/wishlist", tags=["Wishlist"])


@router.get("", response_model=WishlistOut, summary="Get wishlist (empty list + message when empty)")
def get_wishlist(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.view(db, user.id)


@router.post("/items", response_model=WishlistOut, status_code=status.HTTP_201_CREATED,
             summary="Add a product (idempotent)")
def add(data: WishlistAdd, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.add(db, user.id, data.product_id)


@router.get("/check/{product_id}", response_model=WishlistCheck)
def check(product_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return WishlistCheck(product_id=product_id, in_wishlist=svc.check(db, user.id, product_id))


@router.post("/items/{product_id}/move-to-cart", response_model=CartOut,
             summary="Move a wishlist item to the cart (send color_id/size_id for products with variants)")
def move_to_cart(product_id: int, body: MoveToCart = Body(default_factory=MoveToCart),
                 user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.move_to_cart(db, user.id, product_id, body)


@router.delete("/items/{product_id}", response_model=WishlistOut)
def remove(product_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.remove(db, user.id, product_id)


@router.delete("", response_model=WishlistOut, summary="Clear wishlist")
def clear(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.clear(db, user.id)
