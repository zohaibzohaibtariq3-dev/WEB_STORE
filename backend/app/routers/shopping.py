"""Single entry point for Phase 5. In main.py:

    from app.routers.shopping import router as shopping_router
    app.include_router(shopping_router, prefix="/api/v1")
"""
from fastapi import APIRouter

from app.routers import addresses, cart, promo_codes, wishlist

router = APIRouter()
router.include_router(cart.router)
router.include_router(wishlist.router)
router.include_router(addresses.router)
router.include_router(promo_codes.router)
