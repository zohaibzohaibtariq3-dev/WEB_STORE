from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.orders import RefundComplete, RefundOut
from app.schemas.returns import (AdminNote, EligibilityOut, ReceiveReturn, RejectReturn, ReturnCreate, ReturnListItem,
                                 ReturnOut, ReturnPolicyOut)
from app.services import returns_service as svc

router = APIRouter(prefix="/returns", tags=["Returns & refunds"])


@router.get("/policy", response_model=ReturnPolicyOut, summary="Return window and available reasons")
def policy():
    return svc.policy()


@router.get("/eligibility/{order_id}", response_model=EligibilityOut, summary="Can this order be returned, and what quantities?")
def eligibility(order_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.eligibility(db, user.id, order_id)


@router.get("/refunds/history", response_model=Page[RefundOut], summary="My refund history")
def refund_history(page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
                   user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows, total = svc.refund_history(db, user.id, page, page_size)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.post("/orders/{order_id}/refund-request", response_model=RefundOut, status_code=status.HTTP_201_CREATED,
             summary="Request a refund for a cancelled order that was already paid")
def refund_request(order_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.request_cancelled_order_refund(db, user.id, order_id)


@router.get("/admin/list", response_model=Page[ReturnListItem], dependencies=[Depends(require_admin)])
def admin_list(status: Optional[str] = Query(None, pattern="^(requested|approved|rejected|received|refunded|cancelled)$"),
               q: Optional[str] = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
               db: Session = Depends(get_db)):
    rows, total = svc.list_returns(db, None, page, page_size, status_filter=status, q=q, admin=True)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/{return_id}", response_model=ReturnOut, dependencies=[Depends(require_admin)])
def admin_get(return_id: int, db: Session = Depends(get_db)):
    return svc.get_return(db, return_id)


@router.post("", response_model=ReturnOut, status_code=status.HTTP_201_CREATED, summary="Request a return")
def create_return(data: ReturnCreate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.create_return(db, user.id, data)


@router.get("", response_model=Page[ReturnListItem], summary="My return requests")
def my_returns(status: Optional[str] = Query(None, pattern="^(requested|approved|rejected|received|refunded|cancelled)$"),
               page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
               user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows, total = svc.list_returns(db, user.id, page, page_size, status_filter=status)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/{return_id}", response_model=ReturnOut)
def get_return(return_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_return(db, return_id, user.id)


@router.post("/{return_id}/images", response_model=ReturnOut, status_code=status.HTTP_201_CREATED,
             summary="Upload evidence photos (JPEG/PNG/WebP, max 5 MB each, up to 5)")
def upload_images(return_id: int, files: list[UploadFile] = File(...), user=Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return svc.add_images(db, user.id, return_id, files)


@router.post("/{return_id}/cancel", response_model=ReturnOut, summary="Cancel my request (only while pending review)")
def cancel(return_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.cancel_return(db, user.id, return_id)


@router.post("/{return_id}/approve", response_model=ReturnOut, dependencies=[Depends(require_admin)])
def approve(return_id: int, data: AdminNote, db: Session = Depends(get_db)):
    return svc.approve(db, return_id, data.note)


@router.post("/{return_id}/reject", response_model=ReturnOut, dependencies=[Depends(require_admin)])
def reject(return_id: int, data: RejectReturn, db: Session = Depends(get_db)):
    return svc.reject(db, return_id, data.note)


@router.post("/{return_id}/receive", response_model=ReturnOut,
             summary="Admin: goods received back — restocks and creates the pending refund")
def receive(return_id: int, data: ReceiveReturn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    return svc.receive(db, return_id, data.restock, data.note, getattr(admin, "id", None))


@router.post("/{return_id}/complete-refund", response_model=ReturnOut, summary="Admin: refund has been paid out")
def complete_refund(return_id: int, data: RefundComplete, admin=Depends(require_admin), db: Session = Depends(get_db)):
    return svc.complete_refund(db, return_id, data.provider_reference, getattr(admin, "id", None))
