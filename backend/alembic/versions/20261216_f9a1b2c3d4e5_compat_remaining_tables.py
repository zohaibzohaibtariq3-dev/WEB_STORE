"""Add data-preserving compatibility columns for remaining tables.

Revision ID: f9a1b2c3d4e5
Revises: e8c7a9d12f30
Create Date: 2026-12-16
"""

from alembic import op
import sqlalchemy as sa

revision = "f9a1b2c3d4e5"
down_revision = "e8c7a9d12f30"
branch_labels = None
depends_on = None


def _cols(table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def _add(table: str, name: str, col_type, *, nullable: bool = True, server_default=None):
    if name not in _cols(table):
        op.add_column(
            table,
            sa.Column(name, col_type, nullable=nullable, server_default=server_default),
        )


def upgrade():
    _add("addresses", "phone", sa.String(25), nullable=False, server_default="")

    _add("newsletter_subscribers", "status", sa.String(15), nullable=False, server_default="active")
    _add("newsletter_subscribers", "unsubscribe_token", sa.String(64), nullable=False, server_default="")
    _add("newsletter_subscribers", "source", sa.String(40), nullable=True)

    _add("notifications", "data", sa.JSON(), nullable=True)
    _add("notifications", "dedupe_key", sa.String(120), nullable=True)

    _add("orders", "cancelled_at", sa.DateTime(timezone=True), nullable=True)

    _add("promo_code_usages", "discount_amount", sa.Numeric(10, 2), nullable=False, server_default="0")
    _add("promo_code_usages", "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())

    _add("promo_codes", "starts_at", sa.DateTime(timezone=True), nullable=True)

    _add("reviews", "body", sa.Text(), nullable=True)
    _add("reviews", "reviewer_name", sa.String(80), nullable=False, server_default="Customer")
    _add("reviews", "status", sa.String(12), nullable=False, server_default="approved")
    _add("reviews", "moderation_note", sa.String(255), nullable=True)

    _add("shipment_tracking", "occurred_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())
    _add("shipment_tracking", "created_by", sa.BigInteger(), nullable=True)

    _add("shipments", "method_code", sa.String(30), nullable=False, server_default="standard")
    _add("shipments", "method_name", sa.String(80), nullable=False, server_default="Standard Shipping")
    _add("shipments", "shipping_fee", sa.Numeric(10, 2), nullable=False, server_default="0")

    _add("shipping_methods", "free_threshold", sa.Numeric(10, 2), nullable=True)
    _add("shipping_methods", "min_days", sa.Integer(), nullable=False, server_default="3")
    _add("shipping_methods", "max_days", sa.Integer(), nullable=False, server_default="7")
    _add("shipping_methods", "is_default", sa.Boolean(), nullable=False, server_default=sa.false())
    _add("shipping_methods", "sort_order", sa.Integer(), nullable=False, server_default="0")
    _add("shipping_methods", "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())

    _add("website_content", "slug", sa.String(80), nullable=False, server_default="")
    _add("website_content", "page_type", sa.String(25), nullable=False, server_default="page")
    _add("website_content", "body", sa.Text(), nullable=True)
    _add("website_content", "extra", sa.JSON(), nullable=True)
    _add("website_content", "published_at", sa.DateTime(timezone=True), nullable=True)


def downgrade():
    raise RuntimeError("Compatibility columns are retained to preserve data.")
