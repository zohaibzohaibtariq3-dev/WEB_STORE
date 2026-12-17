"""Single entry point for Phase 6. In main.py:

    from app.routers.commerce import router as commerce_router
    app.include_router(commerce_router, prefix="/api/v1")
"""
from fastapi import APIRouter

from app.routers import checkout, orders, payments

router = APIRouter()
router.include_router(checkout.router)
router.include_router(orders.router)
router.include_router(payments.router)
