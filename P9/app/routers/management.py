"""Single entry point for Phase 9. In main.py:

    from app.routers.management import router as management_router
    app.include_router(management_router, prefix="/api/v1")
"""
from app.routers.admin import router  # noqa: F401
