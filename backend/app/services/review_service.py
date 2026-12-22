import os
from decimal import Decimal

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import case, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.catalog import Product
from app.models.engagement import Review, ReviewImage
from app.models.order import Order, OrderItem
from app.schemas.engagement import RatingSummary, ReviewCreate, ReviewEligibility, ReviewUpdate
from app.services.storage import get_storage, safe_delete
from app.utils.uploads import read_image_upload

MAX_REVIEW_IMAGES = 5
_LOAD = (selectinload(Review.images), selectinload(Review.product))
_TRUE = ("1", "true", "yes", "on")


def moderation_on() -> bool:
    """REVIEW_MODERATION=on -> new/edited reviews wait for admin approval (default: off, auto-approved)."""
    return os.getenv("REVIEW_MODERATION", "off").lower() in _TRUE


def purchase_required() -> bool:
    """REVIEWS_REQUIRE_PURCHASE=false lets anyone review; verified-purchase badge is still only for real buyers."""
    return os.getenv("REVIEWS_REQUIRE_PURCHASE", "true").lower() in _TRUE


def display_name(user) -> str:
    first, last = getattr(user, "first_name", None), getattr(user, "last_name", None)
    if first:
        return f"{first} {last[0]}." if last else first
    for attr in ("username", "brand_name"):
        value = getattr(user, attr, None)
        if value:
            return str(value)[:80]
    email = getattr(user, "email", None)
    return email.split("@")[0][:30] if email else "Customer"


def _delivered_order_id(db: Session, user_id, product_id: int) -> int | None:
    return db.scalar(select(Order.id).join(OrderItem, OrderItem.order_id == Order.id)
                     .where(Order.user_id == user_id, Order.status == "delivered", OrderItem.product_id == product_id)
                     .order_by(Order.id.desc()).limit(1))


def _active_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None or product.status != "active":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


def recompute_rating(db: Session, product_id: int) -> None:
    avg, count = db.execute(select(func.avg(Review.rating), func.count(Review.id))
                            .where(Review.product_id == product_id, Review.status == "approved")).one()
    average = Decimal(str(avg)).quantize(Decimal("0.01")) if avg is not None else Decimal("0.00")
    db.execute(update(Product).where(Product.id == product_id)
               .values(average_rating=average, total_reviews=int(count or 0)).execution_options(synchronize_session=False))


def eligibility(db: Session, user, product_id: int) -> ReviewEligibility:
    _active_product(db, product_id)
    reviewed = db.scalar(select(Review.id).where(Review.user_id == user.id, Review.product_id == product_id)) is not None
    purchased = _delivered_order_id(db, user.id, product_id) is not None
    reason = None
    if reviewed:
        reason = "You have already reviewed this product"
    elif purchase_required() and not purchased:
        reason = "Only customers who received this product can review it"
    return ReviewEligibility(product_id=product_id, can_review=reason is None, has_reviewed=reviewed,
                             would_be_verified=purchased, reason=reason)


# ---------------- queries ----------------
def get_review(db: Session, review_id: int) -> Review:
    review = db.scalar(select(Review).where(Review.id == review_id).options(*_LOAD))
    if review is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Review not found")
    return review


def _owned(db: Session, user_id, review_id: int) -> Review:
    review = get_review(db, review_id)
    if review.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Review not found")
    return review


def list_reviews(db: Session, page: int, page_size: int, *, product_id: int | None = None, rating: int | None = None,
                 min_rating: int | None = None, sort: str = "latest", user_id=None, status_filter: str | None = "approved",
                 q: str | None = None):
    conds = []
    if status_filter:
        conds.append(Review.status == status_filter)
    if product_id is not None:
        conds.append(Review.product_id == product_id)
    if rating is not None:
        conds.append(Review.rating == rating)
    if min_rating is not None:
        conds.append(Review.rating >= min_rating)
    if user_id is not None:
        conds.append(Review.user_id == user_id)
    if q:
        like = f"%{q.strip()}%"
        conds.append(Review.title.ilike(like) | Review.body.ilike(like))
    order = {"latest": (Review.created_at.desc(), Review.id.desc()), "oldest": (Review.created_at.asc(), Review.id.asc()),
             "highest": (Review.rating.desc(), Review.id.desc()), "lowest": (Review.rating.asc(), Review.id.desc())}[sort]
    total = db.scalar(select(func.count(Review.id)).where(*conds)) or 0
    rows = db.scalars(select(Review).where(*conds).order_by(*order).offset((page - 1) * page_size)
                      .limit(page_size).options(*_LOAD)).all()
    return rows, total


def summary(db: Session, product_id: int) -> RatingSummary:
    _active_product(db, product_id)
    rows = db.execute(select(Review.rating, func.count(Review.id)).where(
        Review.product_id == product_id, Review.status == "approved").group_by(Review.rating)).all()
    dist = {str(i): 0 for i in range(1, 6)}
    for rating, count in rows:
        dist[str(rating)] = int(count)
    total = sum(dist.values())
    avg = (sum(int(k) * v for k, v in dist.items()) / total) if total else 0
    return RatingSummary(product_id=product_id, average_rating=Decimal(str(round(avg, 2))).quantize(Decimal("0.01")),
                         total_reviews=total, distribution=dist)


# ---------------- customer actions ----------------
def create_review(db: Session, user, data: ReviewCreate) -> Review:
    _active_product(db, data.product_id)
    if db.scalar(select(Review.id).where(Review.user_id == user.id, Review.product_id == data.product_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already reviewed this product. Edit your review instead.")
    order_id = _delivered_order_id(db, user.id, data.product_id)
    if purchase_required() and order_id is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only customers who received this product can review it")
    review = Review(product_id=data.product_id, user_id=user.id, order_id=order_id, rating=data.rating, title=data.title,
                    body=data.body, reviewer_name=display_name(user), is_verified_purchase=order_id is not None,
                    status="pending" if moderation_on() else "approved")
    db.add(review)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already reviewed this product")
    if review.status == "approved":
        recompute_rating(db, review.product_id)
    db.commit()
    return get_review(db, review.id)


def update_review(db: Session, user_id, review_id: int, data: ReviewUpdate) -> Review:
    review = _owned(db, user_id, review_id)
    changes = data.model_dump(exclude_unset=True)
    if "rating" in changes and changes["rating"] is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "rating cannot be empty")
    for k, v in changes.items():
        setattr(review, k, v)
    if review.status == "rejected" or (review.status == "approved" and moderation_on()):
        review.status = "pending"   # edited content goes back through moderation
        review.moderation_note = None
    db.flush()
    recompute_rating(db, review.product_id)
    db.commit()
    return get_review(db, review_id)


def delete_review(db: Session, review_id: int, user_id=None) -> None:
    review = _owned(db, user_id, review_id) if user_id is not None else get_review(db, review_id)
    product_id = review.product_id
    images = [(img.storage_public_id, img.url) for img in review.images]

    db.delete(review)
    db.flush()
    recompute_rating(db, product_id)
    db.commit()

    for public_id, url in images:
        safe_delete(public_id, url)

def add_images(db: Session, user_id, review_id: int, files: list[UploadFile]) -> Review:
    review = _owned(db, user_id, review_id)

    if len(review.images) + len(files) > MAX_REVIEW_IMAGES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"At most {MAX_REVIEW_IMAGES} images per review")

    uploaded = []
    try:
        for file in files:
            data, content_type, ext = read_image_upload(file)
            uploaded.append(get_storage().save(data, "reviews", ext))

        for stored in uploaded:
            review.images.append(
                ReviewImage(url=stored.url, storage_public_id=stored.public_id)
            )

        db.commit()
    except Exception:
        db.rollback()
        for stored in uploaded:
            safe_delete(stored.public_id, stored.url)
        raise

    return get_review(db, review_id)

def remove_image(db: Session, user_id, review_id: int, image_id: int, admin: bool = False) -> Review:
    review = get_review(db, review_id) if admin else _owned(db, user_id, review_id)
    img = next((i for i in review.images if i.id == image_id), None)

    if img is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")

    public_id, url = img.storage_public_id, img.url
    review.images.remove(img)
    db.commit()
    safe_delete(public_id, url)

    return get_review(db, review_id)

def moderate(db: Session, review_id: int, new_status: str, note: str | None = None) -> Review:
    review = get_review(db, review_id)
    review.status = new_status
    review.moderation_note = note if new_status == "rejected" else None
    db.flush()
    recompute_rating(db, review.product_id)
    db.commit()
    return get_review(db, review_id)


