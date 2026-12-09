from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.engagement import NotificationOut, NotificationSend, ReminderResult, UnreadCount
from app.services import notification_service as svc

router = APIRouter(prefix="/notifications", tags=["Notifications"])
_TYPES = "^(order|payment|delivery|return|review_reminder|system)$"


@router.get("", response_model=Page[NotificationOut], summary="My notifications")
def my_notifications(unread_only: bool = False, type: Optional[str] = Query(None, pattern=_TYPES),
                     page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                     user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows, total = svc.list_for_user(db, user.id, page, page_size, unread_only, type)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/unread-count", response_model=UnreadCount)
def unread_count(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return UnreadCount(unread=svc.unread_count(db, user.id))


@router.post("/read-all", response_model=UnreadCount, summary="Mark all as read (returns the new unread count)")
def read_all(user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc.mark_all_read(db, user.id)
    return UnreadCount(unread=svc.unread_count(db, user.id))


@router.get("/admin/list", response_model=Page[NotificationOut], dependencies=[Depends(require_admin)])
def admin_list(user_id: Optional[int] = None, type: Optional[str] = Query(None, pattern=_TYPES),
               page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    rows, total = svc.admin_list(db, page, page_size, user_id, type)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.post("/admin/send", response_model=NotificationOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_admin)], summary="Admin: send a notification to one user")
def admin_send(data: NotificationSend, db: Session = Depends(get_db)):
    return svc.admin_send(db, data.user_id, data.type, data.title, data.message)


@router.post("/admin/review-reminders", response_model=ReminderResult, dependencies=[Depends(require_admin)],
             summary="Admin/cron: remind customers to review products delivered at least N days ago")
def review_reminders(days: int = Query(3, ge=0, le=90), db: Session = Depends(get_db)):
    return ReminderResult(created=svc.send_review_reminders(db, days))


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.mark_read(db, user.id, notification_id)


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notification(notification_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc.delete(db, user.id, notification_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
