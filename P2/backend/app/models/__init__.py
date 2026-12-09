"""Import every model module so Alembic autogenerate and relationship resolution see them all."""
from app.core.database import Base  # noqa: F401
from app.models.address import Address  # noqa: F401
from app.models.base import IdMixin, TimestampMixin  # noqa: F401
from app.models.cart import Cart, CartItem  # noqa: F401
from app.models.catalog import Brand, Category, DressStyle, ProductColor, ProductSize  # noqa: F401
from app.models.content import FAQ, StoreSetting, WebsiteContent  # noqa: F401
from app.models.country import Country  # noqa: F401
from app.models.newsletter import NewsletterSubscriber  # noqa: F401
from app.models.notification import Notification  # noqa: F401
from app.models.order import Order, OrderItem, OrderStatusHistory  # noqa: F401
from app.models.payment import Payment, PaymentMethod, PaymentWebhookEvent, Refund  # noqa: F401
from app.models.product import Product, ProductImage, ProductVariant  # noqa: F401
from app.models.promo import PromoCode, PromoCodeUsage  # noqa: F401
from app.models.returns import ReturnRequest, ReturnRequestImage  # noqa: F401
from app.models.review import Review, ReviewImage  # noqa: F401
from app.models.shipping import Shipment, ShipmentTracking, ShippingMethod  # noqa: F401
from app.models.user import (EmailVerificationToken, PasswordHistory, PasswordResetToken,  # noqa: F401
                             Role, User, UserSession)
from app.models.wishlist import Wishlist, WishlistItem  # noqa: F401
