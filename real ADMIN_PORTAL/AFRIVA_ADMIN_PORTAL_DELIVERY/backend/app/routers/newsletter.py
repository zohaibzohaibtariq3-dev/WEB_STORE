from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.engagement import SubscribeIn, SubscribeOut, SubscriberOut, SubscriberStats, UnsubscribeIn
from app.services import newsletter_service as svc

router = APIRouter(prefix="/newsletter", tags=["Newsletter"])


@router.post("/subscribe", response_model=SubscribeOut, status_code=status.HTTP_201_CREATED,
             summary="Subscribe (201 new, 200 if already subscribed / resubscribed)")
def subscribe(data: SubscribeIn, response: Response, db: Session = Depends(get_db)):
    result, created = svc.subscribe(db, data.email)
    if not created:
        response.status_code = status.HTTP_200_OK
    return result


@router.post("/unsubscribe", status_code=status.HTTP_204_NO_CONTENT,
             summary="Unsubscribe with the token from the unsubscribe link in a newsletter")
def unsubscribe(data: UnsubscribeIn, db: Session = Depends(get_db)):
    svc.unsubscribe_by_token(db, data.token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/unsubscribe", status_code=status.HTTP_204_NO_CONTENT, include_in_schema=False)
def unsubscribe_link(token: str = Query(..., min_length=16, max_length=64), db: Session = Depends(get_db)):
    svc.unsubscribe_by_token(db, token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/unsubscribe-me", status_code=status.HTTP_204_NO_CONTENT, summary="Logged-in user unsubscribes their own email")
def unsubscribe_me(user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc.unsubscribe_email(db, getattr(user, "email", None))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/admin/subscribers", response_model=Page[SubscriberOut], dependencies=[Depends(require_admin)])
def admin_subscribers(status: Optional[str] = Query(None, pattern="^(active|unsubscribed)$"), q: Optional[str] = None,
                      page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    rows, total = svc.list_subscribers(db, page, page_size, status, q)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/stats", response_model=SubscriberStats, dependencies=[Depends(require_admin)])
def admin_stats(db: Session = Depends(get_db)):
    return svc.stats(db)


@router.delete("/admin/subscribers/{subscriber_id}", status_code=204, dependencies=[Depends(require_admin)])
def admin_delete(subscriber_id: int, db: Session = Depends(get_db)):
    svc.delete_subscriber(db, subscriber_id)
    return Response(status_code=204)
