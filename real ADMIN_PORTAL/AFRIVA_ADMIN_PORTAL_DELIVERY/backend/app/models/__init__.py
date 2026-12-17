"""Import every model module so Alembic autogenerate and relationship resolution see them all."""
from app.core.database import Base  # noqa: F401
from app.models.address import Address  # noqa: F401
from app.models.base import IdMixin, TimestampMixin  # noqa: F401
from app.models.cart import Cart, CartItem, Wishlist, WishlistItem  # noqa: F401
from app.models.catalog import (Brand, Category, Product, ProductColor,  # noqa: F401
                                ProductImage, ProductSize, ProductVariant)
from app.models.content import Faq, WebsiteContent  # noqa: F401
from app.models.country import Country  # noqa: F401
from app.models.engagement import (NewsletterSubscriber, Notification,  # noqa: F401
                                   Review, ReviewImage)
from app.models.order import Order, OrderItem, OrderStatusHistory  # noqa: F401
from app.models.payment import Payment, PaymentMethod, PaymentWebhookEvent, Refund  # noqa: F401
from app.models.promo import PromoCode, PromoCodeUsage  # noqa: F401
from app.models.returns import ReturnImage, ReturnItem, ReturnRequest  # noqa: F401
from app.models.shipping import Shipment, ShipmentTracking, ShippingMethod  # noqa: F401
from app.models.user import (EmailVerificationToken, PasswordHistory, PasswordResetToken,  # noqa: F401
                             Role, User, UserSession)
