"""Add runtime model columns that older core tables never received.

Revision ID: a7c4e9f1b2d3
Revises: f9a1b2c3d4e5
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa

revision = "a7c4e9f1b2d3"
down_revision = "f9a1b2c3d4e5"
branch_labels = None
depends_on = None


def _inspector():
    return sa.inspect(op.get_bind())


def _tables() -> set[str]:
    return set(_inspector().get_table_names())


def _cols(table: str) -> set[str]:
    return {c["name"] for c in _inspector().get_columns(table)}


def _col_info(table: str, name: str) -> dict | None:
    for c in _inspector().get_columns(table):
        if c["name"] == name:
            return c
    return None


def _add(table: str, name: str, col_type, *, nullable: bool = True, server_default=None) -> None:
    if table in _tables() and name not in _cols(table):
        op.add_column(
            table,
            sa.Column(name, col_type, nullable=nullable, server_default=server_default),
        )


def _drop_not_null(table: str, name: str) -> None:
    if table not in _tables():
        return
    info = _col_info(table, name)
    if info is not None and not info["nullable"]:
        op.alter_column(table, name, existing_type=info["type"], nullable=True)


def _has_fk(table: str, columns: list[str], referred_table: str) -> bool:
    for fk in _inspector().get_foreign_keys(table):
        if fk["constrained_columns"] == columns and fk["referred_table"] == referred_table:
            return True
    return False


def _has_index(table: str, name: str) -> bool:
    return any(i["name"] == name for i in _inspector().get_indexes(table))


def upgrade() -> None:
    tables = _tables()

    # ---- product_images: active models read/write image_url + public_id ----
    if "product_images" in tables:
        _add("product_images", "image_url", sa.String(500), nullable=True)
        _add("product_images", "public_id", sa.String(255), nullable=True)
        cols = _cols("product_images")
        if "url" in cols:
            op.execute(sa.text(
                "UPDATE product_images SET image_url = url WHERE image_url IS NULL"
            ))
        if "storage_public_id" in cols:
            op.execute(sa.text(
                "UPDATE product_images SET public_id = storage_public_id "
                "WHERE public_id IS NULL AND storage_public_id IS NOT NULL"
            ))
        # Legacy inserts expect url; the ORM now writes image_url/public_id.
        _drop_not_null("product_images", "url")
        if not _col_info("product_images", "image_url")["nullable"] is False:
            op.alter_column("product_images", "image_url", existing_type=sa.String(500), nullable=False)

    # ---- review_images: same column mapping as product_images ----
    if "review_images" in tables:
        _add("review_images", "image_url", sa.String(500), nullable=True)
        _add("review_images", "public_id", sa.String(255), nullable=True)
        _add("review_images", "created_at", sa.DateTime(timezone=True), nullable=False,
             server_default=sa.func.now())
        cols = _cols("review_images")
        if "url" in cols:
            op.execute(sa.text(
                "UPDATE review_images SET image_url = url WHERE image_url IS NULL"
            ))
        if "storage_public_id" in cols:
            op.execute(sa.text(
                "UPDATE review_images SET public_id = storage_public_id "
                "WHERE public_id IS NULL AND storage_public_id IS NOT NULL"
            ))
        _drop_not_null("review_images", "url")
        if not _col_info("review_images", "image_url")["nullable"] is False:
            op.alter_column("review_images", "image_url", existing_type=sa.String(500), nullable=False)

    # ---- reviews: order link used by verified-purchase reviews ----
    if "reviews" in tables:
        _add("reviews", "order_id", sa.BigInteger(), nullable=True)
        if not _has_fk("reviews", ["order_id"], "orders"):
            op.create_foreign_key(
                "fk_reviews_order_id_orders", "reviews", "orders",
                ["order_id"], ["id"], ondelete="SET NULL",
            )

    # ---- cart_items: product_id/timestamps for the current cart models ----
    if "cart_items" in tables:
        _add("cart_items", "product_id", sa.BigInteger(), nullable=True)
        if "product_id" in _cols("products"):
            op.execute(sa.text(
                "UPDATE cart_items ci SET product_id = pv.product_id "
                "FROM product_variants pv "
                "WHERE ci.variant_id = pv.id AND ci.product_id IS NULL"
            ))
        if not _has_fk("cart_items", ["product_id"], "products"):
            op.create_foreign_key(
                "fk_cart_items_product_id_products", "cart_items", "products",
                ["product_id"], ["id"], ondelete="CASCADE",
            )
        if not _has_index("cart_items", "ix_cart_items_product_id"):
            op.create_index("ix_cart_items_product_id", "cart_items", ["product_id"])
        # Products without variants have NULL variant_id.
        _drop_not_null("cart_items", "variant_id")
        _add("cart_items", "created_at", sa.DateTime(timezone=True), nullable=False,
             server_default=sa.func.now())
        _add("cart_items", "updated_at", sa.DateTime(timezone=True), nullable=False,
             server_default=sa.func.now())
        if not _has_index("cart_items", "uq_cart_item_no_variant"):
            op.create_index(
                "uq_cart_item_no_variant", "cart_items", ["cart_id", "product_id"],
                unique=True, postgresql_where=sa.text("variant_id IS NULL"),
                sqlite_where=sa.text("variant_id IS NULL"),
            )
        if _col_info("cart_items", "product_id")["nullable"]:
            op.alter_column("cart_items", "product_id", existing_type=sa.BigInteger(), nullable=False)

    # ---- wishlist_items: timestamp used by ordering/API output ----
    if "wishlist_items" in tables:
        _add("wishlist_items", "created_at", sa.DateTime(timezone=True), nullable=False,
             server_default=sa.func.now())

    # ---- payment_methods: description plus legacy type column made optional ----
    if "payment_methods" in tables:
        _add("payment_methods", "description", sa.Text(), nullable=True)
        _drop_not_null("payment_methods", "type")


def downgrade() -> None:
    raise RuntimeError("Runtime compatibility columns are retained to preserve data.")
