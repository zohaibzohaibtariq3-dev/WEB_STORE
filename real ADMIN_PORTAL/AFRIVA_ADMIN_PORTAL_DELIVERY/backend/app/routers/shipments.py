from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.shipping import (DeliveryOut, ShipmentListItem, ShipmentStatus, ShipmentUpdate, ShippingMethodCreate,
                                  ShippingMethodOut, ShippingMethodUpdate, ShippingOptionOut, TrackingEventIn)
from app.services import shipping_service as svc

router = APIRouter(prefix="/shipments", tags=["Delivery & tracking"])


# ---- shipping methods ----
@router.get("/methods", response_model=list[ShippingOptionOut], summary="Active shipping methods and delivery estimates")
def methods(db: Session = Depends(get_db)):
    return [svc.to_option_out(o) for o in svc.active_options(db)]


@router.get("/methods/admin", response_model=list[ShippingMethodOut], dependencies=[Depends(require_admin)],
            summary="Admin: all shipping methods (including inactive)")
def methods_admin(db: Session = Depends(get_db)):
    return svc.list_method_rows(db)


@router.post("/methods", response_model=ShippingMethodOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_admin)], summary="Admin: create a shipping method / delivery fee rule")
def create_method(data: ShippingMethodCreate, db: Session = Depends(get_db)):
    return svc.create_method(db, data)


@router.patch("/methods/{method_id}", response_model=ShippingMethodOut, dependencies=[Depends(require_admin)])
def update_method(method_id: int, data: ShippingMethodUpdate, db: Session = Depends(get_db)):
    return svc.update_method(db, method_id, data)


@router.delete("/methods/{method_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_method(method_id: int, db: Session = Depends(get_db)):
    svc.delete_method(db, method_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- admin shipments ----
@router.get("/admin/list", response_model=Page[ShipmentListItem], dependencies=[Depends(require_admin)])
def admin_list(status: Optional[ShipmentStatus] = None, q: Optional[str] = Query(None, description="Tracking number"),
               page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    rows, total = svc.list_shipments(db, page, page_size, status, q)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/order/{order_id}", response_model=DeliveryOut, dependencies=[Depends(require_admin)])
def admin_get(order_id: int, db: Session = Depends(get_db)):
    return svc.admin_get(db, order_id)


@router.patch("/admin/order/{order_id}", response_model=DeliveryOut, summary="Admin: set courier, tracking number, ETA")
def admin_update(order_id: int, data: ShipmentUpdate, _=Depends(require_admin), db: Session = Depends(get_db)):
    return svc.admin_update(db, order_id, data)


@router.post("/admin/order/{order_id}/events", response_model=DeliveryOut, status_code=status.HTTP_201_CREATED,
             summary="Admin: update delivery status (keeps the order status in sync)")
def admin_add_event(order_id: int, data: TrackingEventIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    return svc.add_event(db, order_id, data, getattr(admin, "id", None))


# ---- customer ----
@router.get("/track/{tracking_number}", response_model=DeliveryOut, summary="Track one of my shipments by tracking number")
def track(tracking_number: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.customer_by_tracking(db, user.id, tracking_number)


@router.get("/order/{order_id}", response_model=DeliveryOut, summary="Delivery details and tracking history for my order")
def delivery_details(order_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.customer_delivery(db, user.id, order_id)
