from typing import Optional

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.repositories.catalog_repository import paginate_meta
from app.schemas.catalog import Page
from app.schemas.engagement import (RatingSummary, RejectReview, ReviewAdminOut, ReviewCreate, ReviewEligibility,
                                    ReviewOut, ReviewSort, ReviewUpdate)
from app.services import review_service as svc

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.get("", response_model=Page[ReviewOut], summary="All approved reviews (e.g. testimonials)")
def all_reviews(product_id: Optional[int] = None, rating: Optional[int] = Query(None, ge=1, le=5),
                min_rating: Optional[int] = Query(None, ge=1, le=5), sort: ReviewSort = "latest",
                q: Optional[str] = None, page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
                db: Session = Depends(get_db)):
    rows, total = svc.list_reviews(db, page, page_size, product_id=product_id, rating=rating, min_rating=min_rating,
                                   sort=sort, q=q)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/mine", response_model=Page[ReviewOut], summary="My reviews (including pending/rejected)")
def my_reviews(page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
               user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows, total = svc.list_reviews(db, page, page_size, user_id=user.id, status_filter=None)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/admin/list", response_model=Page[ReviewAdminOut], dependencies=[Depends(require_admin)],
            summary="Admin: moderation queue / all reviews")
def admin_list(status: Optional[str] = Query(None, pattern="^(pending|approved|rejected)$"),
               product_id: Optional[int] = None, rating: Optional[int] = Query(None, ge=1, le=5),
               page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    rows, total = svc.list_reviews(db, page, page_size, product_id=product_id, rating=rating, status_filter=status)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/eligibility/{product_id}", response_model=ReviewEligibility)
def eligibility(product_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.eligibility(db, user, product_id)


@router.get("/product/{product_id}", response_model=Page[ReviewOut], summary="Reviews of a product")
def product_reviews(product_id: int, rating: Optional[int] = Query(None, ge=1, le=5), sort: ReviewSort = "latest",
                    page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    svc._active_product(db, product_id)
    rows, total = svc.list_reviews(db, page, page_size, product_id=product_id, rating=rating, sort=sort)
    return {"items": rows, **paginate_meta(total, page, page_size)}


@router.get("/product/{product_id}/summary", response_model=RatingSummary, summary="Average rating and star distribution")
def product_summary(product_id: int, db: Session = Depends(get_db)):
    return svc.summary(db, product_id)


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED, summary="Submit a review")
def create_review(data: ReviewCreate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.create_review(db, user, data)


@router.patch("/{review_id}", response_model=ReviewOut)
def update_review(review_id: int, data: ReviewUpdate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.update_review(db, user.id, review_id, data)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete my review")
def delete_review(review_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc.delete_review(db, review_id, user_id=user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{review_id}/images", response_model=ReviewOut, status_code=status.HTTP_201_CREATED,
             summary="Upload photos (JPEG/PNG/WebP, max 5 MB each, up to 5)")
def upload_images(review_id: int, files: list[UploadFile] = File(...), user=Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return svc.add_images(db, user.id, review_id, files)


@router.delete("/{review_id}/images/{image_id}", response_model=ReviewOut)
def remove_image(review_id: int, image_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.remove_image(db, user.id, review_id, image_id)


@router.post("/{review_id}/approve", response_model=ReviewAdminOut, dependencies=[Depends(require_admin)])
def approve(review_id: int, db: Session = Depends(get_db)):
    return svc.moderate(db, review_id, "approved")


@router.post("/{review_id}/reject", response_model=ReviewAdminOut, dependencies=[Depends(require_admin)])
def reject(review_id: int, data: RejectReview, db: Session = Depends(get_db)):
    return svc.moderate(db, review_id, "rejected", data.reason)


@router.delete("/admin/{review_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)],
               summary="Admin: delete any review")
def admin_delete(review_id: int, db: Session = Depends(get_db)):
    svc.delete_review(db, review_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
