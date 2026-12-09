"""Import every model module here so Alembic's autogenerate can see them."""
from app.core.database import Base  # noqa: F401
from app.models.base import IdMixin, TimestampMixin  # noqa: F401
