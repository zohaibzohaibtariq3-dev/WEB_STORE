from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.shopping import CartItemAdd, CartItemUpdate, CartOut, PromoCodeIn
from app.services import cart_service as svc

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.get("", response_model=CartOut, summary="Current cart with server-calculated totals")
def get_cart(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.view_cart(db, user.id)


@router.post("/items", response_model=CartOut, status_code=status.HTTP_201_CREATED,
             summary="Add a product (with color/size) to the cart")
def add_item(data: CartItemAdd, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.add_item(db, user.id, data.product_id, data.quantity, data.color_id, data.size_id)


@router.patch("/items/{item_id}", response_model=CartOut)
def update_item(item_id: int, data: CartItemUpdate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.update_item(db, user.id, item_id, data.quantity)


@router.delete("/items/{item_id}", response_model=CartOut)
def remove_item(item_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.remove_item(db, user.id, item_id)


@router.delete("", response_model=CartOut, summary="Clear the cart")
def clear_cart(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.clear_cart(db, user.id)


@router.post("/promo", response_model=CartOut, summary="Apply a promo code to the cart")
def apply_promo(data: PromoCodeIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.apply_promo(db, user.id, data.code)


@router.delete("/promo", response_model=CartOut, summary="Remove the applied promo code")
def remove_promo(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.remove_promo(db, user.id)
