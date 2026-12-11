from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models.catalog import Brand, Product
from app.models.content import WebsiteContent
from app.models.engagement import Review
from app.repositories.catalog_repository import BrandRepository, CategoryRepository, ProductRepository
from app.schemas.content import HomeStats
from app.services import review_service


def _customer_count(db: Session) -> int:
    users = Base.metadata.tables.get("users")
    return int(db.scalar(select(func.count()).select_from(users)) or 0) if users is not None else 0


def stats(db: Session) -> HomeStats:
    products = db.scalar(select(func.count(Product.id)).where(Product.status == "active")) or 0
    brands = db.scalar(select(func.count(Brand.id)).where(Brand.is_active.is_(True))) or 0
    reviews = db.scalar(select(func.count(Review.id)).where(Review.status == "approved")) or 0
    return HomeStats(customers=_customer_count(db), products=int(products), brands=int(brands), reviews=int(reviews))


def home(db: Session, product_limit: int = 8, review_limit: int = 6) -> dict:
    banner = db.scalar(select(WebsiteContent).where(WebsiteContent.page_type == "banner", WebsiteContent.is_published.is_(True))
                       .order_by(WebsiteContent.id).limit(1))
    categories, _ = CategoryRepository.list_page(db, None, None, True, True, 1, 12)
    brands, _ = BrandRepository.list_page(db, None, True, True, 1, 12)
    reviews, _ = review_service.list_reviews(db, 1, review_limit, min_rating=4, sort="latest")
    return {
        "banner": banner,
        "new_arrivals": ProductRepository.new_arrivals(db, product_limit),
        "top_sellers": ProductRepository.top_sellers(db, product_limit),
        "featured_products": ProductRepository.featured(db, product_limit),
        "featured_brands": brands,
        "categories": categories,
        "dress_styles": ProductRepository.dress_styles(db),
        "stats": stats(db),
        "reviews": reviews,
    }
