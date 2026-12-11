from typing import Optional

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.orders import (CancelIn, OrderListItem, OrderOut, OrderStatus, ReorderOut, StatusUpdateIn,
                                TrackingOut)
from app.services import order_service as svc

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("", response_model=Page[OrderListItem], summary="My orders (order history)")
def my_orders(status: Optional[OrderStatus] = None, page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
              user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows, total = svc.list_orders(db, user.id, page, page_size, status_filter=status)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/list", response_model=Page[OrderListItem], dependencies=[Depends(require_admin)],
            summary="Admin: all orders")
def admin_orders(status: Optional[OrderStatus] = None, payment_status: Optional[str] = None, q: Optional[str] = None,
                 page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    rows, total = svc.list_orders(db, None, page, page_size, status_filter=status, payment_status=payment_status,
                                  q=q, admin=True)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/{order_id}", response_model=OrderOut, dependencies=[Depends(require_admin)])
def admin_order(order_id: int, db: Session = Depends(get_db)):
    return svc.get_order(db, order_id)


@router.get("/number/{order_number}", response_model=OrderOut)
def order_by_number(order_number: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_order_by_number(db, order_number, user.id)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_order(db, order_id, user_id=user.id)


@router.get("/{order_id}/tracking", response_model=TrackingOut, summary="Order status timeline")
def track_order(order_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    o = svc.get_order(db, order_id, user_id=user.id)
    return TrackingOut(order_number=o.order_number, status=o.status, payment_status=o.payment_status,
                       history=o.status_history)


@router.post("/{order_id}/cancel", response_model=OrderOut, summary="Cancel (only while pending or confirmed)")
def cancel_order(order_id: int, data: CancelIn = Body(default_factory=CancelIn), user=Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return svc.cancel_order(db, user.id, order_id, data.reason)


@router.post("/{order_id}/reorder", response_model=ReorderOut, summary="Add the items of a previous order to the cart")
def reorder(order_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    cart, added, skipped = svc.reorder(db, user.id, order_id)
    return ReorderOut(cart=cart, added=added, skipped=skipped)


@router.patch("/{order_id}/status", response_model=OrderOut, summary="Admin: update order status")
def update_status(order_id: int, data: StatusUpdateIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    return svc.admin_update_status(db, order_id, data.status, getattr(admin, "id", None), data.note)
