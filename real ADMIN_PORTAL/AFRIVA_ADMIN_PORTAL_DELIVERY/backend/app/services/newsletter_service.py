import secrets
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.engagement import NewsletterSubscriber
from app.schemas.engagement import SubscribeOut, SubscriberStats


def _by_email(db: Session, email: str) -> NewsletterSubscriber | None:
    return db.scalar(select(NewsletterSubscriber).where(NewsletterSubscriber.email == email.lower()))


def subscribe(db: Session, email: str, source: str | None = "website") -> tuple[SubscribeOut, bool]:
    """Returns (result, created). Duplicates are reported without error and without revealing anything else."""
    existing = _by_email(db, email)
    if existing is not None:
        if existing.status == "active":
            return SubscribeOut(status="already_subscribed", message="You are already subscribed"), False
        existing.status, existing.unsubscribed_at = "active", None
        existing.subscribed_at = datetime.now(timezone.utc)
        db.commit()
        return SubscribeOut(status="resubscribed", message="Welcome back! You are subscribed again"), False
    sub = NewsletterSubscriber(email=email.lower(), status="active", unsubscribe_token=secrets.token_urlsafe(32), source=source)
    db.add(sub)
    try:
        db.commit()
    except IntegrityError:  # concurrent duplicate
        db.rollback()
        return SubscribeOut(status="already_subscribed", message="You are already subscribed"), False
    return SubscribeOut(status="subscribed", message="Thanks for subscribing!"), True


def _unsubscribe(db: Session, sub: NewsletterSubscriber | None) -> None:
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Subscription not found")
    if sub.status == "active":
        sub.status, sub.unsubscribed_at = "unsubscribed", datetime.now(timezone.utc)
        db.commit()


def unsubscribe_by_token(db: Session, token: str) -> None:
    _unsubscribe(db, db.scalar(select(NewsletterSubscriber).where(NewsletterSubscriber.unsubscribe_token == token)))


def unsubscribe_email(db: Session, email: str | None) -> None:
    if not email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Your account has no email address")
    _unsubscribe(db, _by_email(db, email))


def list_subscribers(db: Session, page: int, page_size: int, status_filter: str | None, q: str | None):
    conds = []
    if status_filter:
        conds.append(NewsletterSubscriber.status == status_filter)
    if q:
        conds.append(NewsletterSubscriber.email.ilike(f"%{q.strip().lower()}%"))
    total = db.scalar(select(func.count(NewsletterSubscriber.id)).where(*conds)) or 0
    rows = db.scalars(select(NewsletterSubscriber).where(*conds).order_by(NewsletterSubscriber.id.desc())
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return rows, total


def stats(db: Session) -> SubscriberStats:
    rows = dict(db.execute(select(NewsletterSubscriber.status, func.count(NewsletterSubscriber.id))
                           .group_by(NewsletterSubscriber.status)).all())
    active, gone = int(rows.get("active", 0)), int(rows.get("unsubscribed", 0))
    return SubscriberStats(active=active, unsubscribed=gone, total=active + gone)


def delete_subscriber(db: Session, subscriber_id: int) -> None:
    sub = db.get(NewsletterSubscriber, subscriber_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Subscriber not found")
    db.delete(sub)
    db.commit()
