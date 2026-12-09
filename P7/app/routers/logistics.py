"""Single entry point for Phase 7. In main.py:

    from app.routers.logistics import router as logistics_router
    app.include_router(logistics_router, prefix="/api/v1")
"""
from fastapi import APIRouter

from app.routers import returns, shipments

router = APIRouter()
router.include_router(shipments.router)
router.include_router(returns.router)
