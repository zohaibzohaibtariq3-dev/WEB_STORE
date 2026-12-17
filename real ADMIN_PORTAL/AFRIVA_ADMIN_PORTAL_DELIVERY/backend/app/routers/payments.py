from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.orders import (BankReferenceIn, PaymentMethodOut, PaymentMethodUpdate, PaymentOut, RefundComplete,
                                RefundCreate, RefundOut, RejectIn)
from app.services import payment_service as svc

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("/methods", response_model=list[PaymentMethodOut], summary="Available payment methods")
def methods(db: Session = Depends(get_db)):
    return svc.list_methods(db)


@router.patch("/methods/{code}", response_model=PaymentMethodOut, dependencies=[Depends(require_admin)],
              summary="Admin: edit a method (e.g. bank account details in `instructions`, enable/disable)")
def update_method(code: str, data: PaymentMethodUpdate, db: Session = Depends(get_db)):
    return svc.update_method(db, code, data)


@router.post("/webhook/{provider}", summary="Gateway webhook (signature verified; never trusts the frontend)")
async def webhook(provider: str, request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    return await run_in_threadpool(svc.handle_webhook, db, provider, request.headers, raw)


@router.get("", response_model=Page[PaymentOut], summary="My payment history")
def my_payments(page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
                user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows, total = svc.list_payments(db, user.id, page, page_size)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/list", response_model=Page[PaymentOut], dependencies=[Depends(require_admin)])
def admin_payments(status: Optional[str] = None, method: Optional[str] = None, page: int = Query(1, ge=1),
                   page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    rows, total = svc.list_payments(db, None, page, page_size, admin=True, status_filter=status, method=method)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.post("/orders/{order_id}/retry", response_model=PaymentOut, summary="Start a new online payment attempt")
def retry_online(order_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.retry_online(db, user.id, order_id)


@router.post("/refunds/{refund_id}/complete", response_model=RefundOut, dependencies=[Depends(require_admin)],
             summary="Admin: mark a refund as paid out")
def complete_refund(refund_id: int, data: RefundComplete, db: Session = Depends(get_db)):
    return svc.complete_refund(db, refund_id, data.provider_reference)


@router.get("/{payment_id}", response_model=PaymentOut)
def get_payment(payment_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.get_payment(db, payment_id, user.id)


@router.post("/{payment_id}/bank-reference", response_model=PaymentOut,
             summary="Submit your bank transfer reference for admin confirmation")
def bank_reference(payment_id: int, data: BankReferenceIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.submit_bank_reference(db, user.id, payment_id, data.transfer_reference)


@router.post("/{payment_id}/confirm", response_model=PaymentOut, summary="Admin: confirm COD/bank payment received")
def confirm(payment_id: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    return svc.admin_confirm(db, payment_id, getattr(admin, "id", None))


@router.post("/{payment_id}/reject", response_model=PaymentOut, dependencies=[Depends(require_admin)],
             summary="Admin: reject a payment (e.g. transfer not found)")
def reject(payment_id: int, data: RejectIn, db: Session = Depends(get_db)):
    return svc.admin_reject(db, payment_id, data.reason)


@router.post("/{payment_id}/refunds", response_model=RefundOut, status_code=201, summary="Admin: record a refund")
def create_refund(payment_id: int, data: RefundCreate, admin=Depends(require_admin), db: Session = Depends(get_db)):
    return svc.create_refund(db, payment_id, data, getattr(admin, "id", None))


@router.get("/{payment_id}/refunds", response_model=list[RefundOut], dependencies=[Depends(require_admin)])
def list_refunds(payment_id: int, db: Session = Depends(get_db)):
    return svc.list_refunds(db, payment_id)
