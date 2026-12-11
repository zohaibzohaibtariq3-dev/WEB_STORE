"""Single entry point for Phase 4. In main.py:

    from app.routers.catalog import router as catalog_router
    app.include_router(catalog_router, prefix="/api/v1")
"""
from fastapi import APIRouter

from app.routers import brands, categories, products

router = APIRouter()
router.include_router(categories.router)
router.include_router(brands.router)
router.include_router(products.router)
