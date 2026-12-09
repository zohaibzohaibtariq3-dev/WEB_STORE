from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.admin import (AdminRefundOut, AdminUserDetail, AdminUserOut, BestSeller, DashboardOut, RevenueSeries,
                               SetActive, SetRole, StockItem)
from app.schemas.catalog import Page
from app.services import admin_service as svc
from app.services import admin_users as users

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


def _not_self(admin, user_id: str) -> None:
    if str(getattr(admin, "id", "")) == str(user_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "You cannot change your own account from the admin API")


# ---------------- dashboard ----------------
@router.get("/dashboard", response_model=DashboardOut,
            summary="Dashboard: totals, revenue, orders, items needing attention, recent orders, best sellers, low stock")
def dashboard(days: int = Query(30, ge=1, le=365, description="Window for period figures and best sellers"),
              db: Session = Depends(get_db)):
    return svc.dashboard(db, days)


@router.get("/dashboard/revenue", response_model=RevenueSeries, summary="Paid revenue per day or month")
def revenue(days: int = Query(30, ge=1, le=366), group: Literal["day", "month"] = "day", db: Session = Depends(get_db)):
    return svc.revenue_series(db, days, group)


@router.get("/products/best-selling", response_model=list[BestSeller])
def best_selling(days: int = Query(30, ge=1, le=365), limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return svc.best_selling(db, days, limit)


@router.get("/products/low-stock", response_model=list[StockItem],
            summary="Variants / products at or below the stock threshold (default LOW_STOCK_THRESHOLD=5)")
def low_stock(threshold: Optional[int] = Query(None, ge=0, le=100000), limit: int = Query(50, ge=1, le=500),
              db: Session = Depends(get_db)):
    return svc.low_stock_items(db, threshold if threshold is not None else svc.low_stock_threshold(), limit)


# ---------------- refunds ----------------
@router.get("/refunds", response_model=Page[AdminRefundOut],
            summary="All refunds (complete them via POST /payments/refunds/{id}/complete)")
def refunds(status: Optional[str] = Query(None, pattern="^(pending|completed|failed)$"), page: int = Query(1, ge=1),
            page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    items, total = svc.list_refunds(db, status, page, page_size)
    return {"items": items, **paginate_meta(total, page, page_size)}


# ---------------- users ----------------
@router.get("/users", response_model=Page[AdminUserOut], summary="Search and filter users")
def list_users(q: Optional[str] = Query(None, description="email, username or name"), is_active: Optional[bool] = None,
               role: Optional[Literal["admin", "customer"]] = None, page: int = Query(1, ge=1),
               page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    items, total = users.list_users(db, q, is_active, role, page, page_size)
    return {"items": items, **paginate_meta(total, page, page_size)}


@router.get("/users/{user_id}", response_model=AdminUserDetail, summary="User profile with order/review/return stats")
def get_user(user_id: str, db: Session = Depends(get_db)):
    return users.user_detail(db, user_id)


@router.patch("/users/{user_id}/status", response_model=AdminUserOut, summary="Activate or deactivate an account")
def set_status(user_id: str, data: SetActive, admin=Depends(require_admin), db: Session = Depends(get_db)):
    _not_self(admin, user_id)
    return users.set_active(db, user_id, data.is_active)


@router.patch("/users/{user_id}/role", response_model=AdminUserOut, summary="Make a user an admin or a customer")
def set_role(user_id: str, data: SetRole, admin=Depends(require_admin), db: Session = Depends(get_db)):
    _not_self(admin, user_id)
    return users.set_role(db, user_id, data.role)
