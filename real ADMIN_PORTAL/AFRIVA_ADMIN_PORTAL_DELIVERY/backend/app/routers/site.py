"""Single entry point for Phase 8. In main.py:

    from app.routers.site import router as site_router
    from app.services.notification_service import register_event_handlers

    app.include_router(site_router, prefix="/api/v1")
    register_event_handlers()          # turns order/payment/delivery/return events into notifications
"""
from fastapi import APIRouter

from app.routers import content, home, newsletter, notifications, reviews

router = APIRouter()
router.include_router(home.router)
router.include_router(reviews.router)
router.include_router(notifications.router)
router.include_router(newsletter.router)
router.include_router(content.router)
