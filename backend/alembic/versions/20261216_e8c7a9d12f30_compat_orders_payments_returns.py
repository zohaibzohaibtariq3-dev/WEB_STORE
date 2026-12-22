"""Add data-preserving compatibility fields for the live legacy schema.

No legacy column is renamed or dropped. Where the legacy model does not contain
enough information to split a discount or infer a return quantity, the migration
stops before changing data so an operator can map those records explicitly.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e8c7a9d12f30"
down_revision = "d4a8f6c21b90"
branch_labels = None
depends_on = None


def _inspector():
    return sa.inspect(op.get_bind())


def _columns(table):
    return {column["name"]: column for column in _inspector().get_columns(table)}


def _add_column(table, name, column_type, nullable=True, server_default=None):
    if name not in _columns(table):
        op.add_column(table, sa.Column(name, column_type, nullable=nullable,
                                       server_default=server_default))


def _copy(table, target, expression, predicate=None):
    columns = _columns(table)
    if target not in columns:
        return
    where = f'"{target}" IS NULL'
    if predicate:
        where += f" AND ({predicate})"
    op.execute(sa.text(f'UPDATE "{table}" SET "{target}" = {expression} WHERE {where}'))


def _require_no_rows(table, message):
    if _inspector().has_table(table):
        count = op.get_bind().execute(sa.text(f'SELECT count(*) FROM "{table}"')).scalar_one()
        if count:
            raise RuntimeError(message)


def _set_not_null(table, column):
    nulls = op.get_bind().execute(
        sa.text(f'SELECT count(*) FROM "{table}" WHERE "{column}" IS NULL')
    ).scalar_one()
    if nulls:
        raise RuntimeError(f"Cannot require {table}.{column}: {nulls} rows have no safe legacy mapping")
    op.alter_column(table, column, nullable=False)


def _ensure_fk(table, column, referred_table, ondelete, name):
    action = ondelete.upper()
    matches = [fk for fk in _inspector().get_foreign_keys(table)
               if fk.get("constrained_columns") == [column] and fk.get("referred_table") == referred_table]
    if len(matches) == 1 and (matches[0].get("options", {}).get("ondelete") or "").upper() == action:
        return
    for fk in matches:
        if fk.get("name"):
            op.drop_constraint(fk["name"], table, type_="foreignkey")
    op.create_foreign_key(name, table, referred_table, [column], ["id"], ondelete=action)


def _ensure_index(table, name, columns, unique=False):
    indexes = _inspector().get_indexes(table)
    if any(index.get("column_names") == columns and index.get("unique") == unique for index in indexes):
        return
    op.create_index(name, table, columns, unique=unique)


def _ensure_check(table, name, sqltext):
    if not any(check.get("name") == name for check in _inspector().get_check_constraints(table)):
        op.create_check_constraint(name, table, sqltext)


def upgrade():
    inspector = _inspector()

    # A legacy return row has one order_item_id but no quantity. Do not guess
    # that it represents the entire purchased quantity or lose its semantics.
    return_columns = _columns("return_requests")
    if "quantity" not in return_columns:
        _require_no_rows(
            "return_requests",
            "Legacy return_requests contains rows but no return quantity. Preserve the database and prepare an explicit per-return quantity mapping before upgrading.",
        )
    if inspector.has_table("refunds"):
        statuses = set(op.get_bind().execute(sa.text("SELECT DISTINCT status FROM refunds")).scalars())
        unknown = statuses - {"pending", "completed", "failed"}
        if unknown:
            raise RuntimeError(f"Refund statuses need an explicit transition mapping before upgrade: {sorted(unknown)}")

    # Order items: retain snapshot columns and copy into the API's canonical
    # names. Existing monetary totals are copied exactly. The legacy schema has
    # no original/list-price source, so preserve that value as unknown (NULL).
    _add_column("order_items", "product_name", sa.String(200))
    _add_column("order_items", "sku", sa.String(64))
    _add_column("order_items", "color", sa.String(50))
    _add_column("order_items", "size", sa.String(20))
    _add_column("order_items", "image_url", sa.String(500))
    _add_column("order_items", "original_price", sa.Numeric(12, 2))
    _add_column("order_items", "line_discount", sa.Numeric(12, 2))
    _add_column("order_items", "line_total", sa.Numeric(12, 2))
    columns = _columns("order_items")
    for target, source in (("product_name", "product_name_snapshot"), ("sku", "sku_snapshot"),
                           ("color", "color_name_snapshot"), ("size", "size_name_snapshot"),
                           ("line_total", "total_price")):
        if source in columns:
            _copy("order_items", target, f'"{source}"')
    if "total_price" in columns:
        inconsistent = op.get_bind().execute(sa.text(
            "SELECT count(*) FROM order_items WHERE total_price <> unit_price * quantity"
        )).scalar_one()
        if inconsistent:
            raise RuntimeError(
                "Legacy order_items totals do not equal unit_price * quantity. Their discount semantics are unknown; preserve the database and map them explicitly."
            )
        _copy("order_items", "line_discount", "0")
    _set_not_null("order_items", "product_name")
    _set_not_null("order_items", "line_total")
    _set_not_null("order_items", "line_discount")
    item_columns = _columns("order_items")
    product_fk = next((fk for fk in _inspector().get_foreign_keys("order_items")
                       if fk.get("constrained_columns") == ["product_id"]), None)
    if product_fk and (product_fk.get("options", {}).get("ondelete") or "").upper() != "SET NULL":
        op.drop_constraint(product_fk["name"], "order_items", type_="foreignkey")
    if not item_columns["product_id"]["nullable"]:
        op.alter_column("order_items", "product_id", nullable=True)
    _ensure_fk("order_items", "product_id", "products", "SET NULL", "fk_order_items_product_id_products")
    _ensure_check("order_items", "ck_order_item_qty_positive", "quantity > 0")
    _ensure_check("order_items", "ck_order_item_line_total",
                  "line_total = unit_price * quantity - line_discount")
    _ensure_check("order_items", "ck_order_item_amounts_non_negative",
                  "unit_price >= 0 AND (original_price IS NULL OR original_price >= 0) AND line_discount >= 0")

    # Orders: preserve old names and values while introducing canonical fields.
    order_columns = _columns("orders")
    _add_column("orders", "status", sa.String(20))
    _add_column("orders", "payment_method", sa.String(30))
    _add_column("orders", "product_discount", sa.Numeric(12, 2))
    _add_column("orders", "promo_discount", sa.Numeric(12, 2))
    _add_column("orders", "discount_total", sa.Numeric(12, 2))
    _add_column("orders", "total", sa.Numeric(12, 2))
    _add_column("orders", "currency", sa.String(3))
    _add_column("orders", "promo_code", sa.String(32))
    _add_column("orders", "shipping_address", postgresql.JSONB())
    _add_column("orders", "cancel_reason", sa.String(255))
    columns = _columns("orders")
    if "order_status" in columns:
        _copy("orders", "status", '"order_status"')
    if "discount_amount" in columns:
        _copy("orders", "discount_total", '"discount_amount"')
    if "total_amount" in columns:
        _copy("orders", "total", '"total_amount"')
    if "shipping_address_snapshot" in columns:
        _copy("orders", "shipping_address", '"shipping_address_snapshot"')
    if "payment_method_id" in columns:
        _copy("orders", "payment_method", "(SELECT code FROM payment_methods WHERE id = orders.payment_method_id)")
    if "promo_code_id" in columns and inspector.has_table("promo_codes"):
        _copy("orders", "promo_code", "(SELECT code FROM promo_codes WHERE id = orders.promo_code_id)")
    if "currency" not in order_columns:
        _copy("orders", "currency", "(SELECT currency FROM payments WHERE payments.order_id = orders.id LIMIT 1)")
    for required in ("status", "payment_method", "discount_total", "total", "currency", "shipping_address"):
        _set_not_null("orders", required)
    _ensure_check("orders", "ck_order_total_nonneg", "total >= 0")
    bad_totals = op.get_bind().execute(sa.text(
        "SELECT count(*) FROM orders WHERE total <> subtotal - discount_total + delivery_fee"
    )).scalar_one()
    if bad_totals:
        raise RuntimeError("Legacy order totals do not reconcile with subtotal, discount, and delivery fee.")
    _ensure_check("orders", "ck_order_total_matches_components",
                  "total = subtotal - discount_total + delivery_fee")
    _ensure_index("orders", "ix_orders_status", ["status"])
    _ensure_index("orders", "ix_orders_payment_status", ["payment_status"])
    order_unique = _inspector().get_unique_constraints("orders")
    if not any(u.get("column_names") == ["user_id", "idempotency_key"] for u in order_unique):
        op.create_unique_constraint("uq_orders_user_idempotency", "orders", ["user_id", "idempotency_key"])
    # The aggregate legacy discount is preserved, but its product/promo split
    # is unknown. Leave both split columns NULL; return logic blocks an
    # estimated refund until the split is verified rather than inventing one.

    # Order history has a single legacy status column. Reconstruct its adjacent
    # transitions in timestamp/id order and retain the old column.
    history = _columns("order_status_history")
    _add_column("order_status_history", "from_status", sa.String(30))
    _add_column("order_status_history", "to_status", sa.String(30))
    if "status" in history:
        _copy("order_status_history", "to_status", '"status"')
        op.execute(sa.text("""
            WITH ordered AS (
                SELECT id, lag(status) OVER (PARTITION BY order_id ORDER BY created_at, id) AS previous
                FROM order_status_history
            )
            UPDATE order_status_history h SET from_status = ordered.previous
            FROM ordered WHERE h.id = ordered.id AND h.from_status IS NULL
        """))
    _set_not_null("order_status_history", "to_status")

    # Payment methods and transactions.
    _add_column("payment_methods", "instructions", sa.Text())
    _add_column("payment_methods", "sort_order", sa.Integer(), nullable=False, server_default="0")
    _add_column("payments", "method_code", sa.String(30))
    _add_column("payments", "user_id", _columns("orders")["user_id"]["type"])
    _add_column("payments", "provider_reference", sa.String(120))
    _add_column("payments", "checkout_url", sa.String(500))
    payment_columns = _columns("payments")
    if "payment_method_id" in payment_columns:
        _copy("payments", "method_code", "(SELECT code FROM payment_methods WHERE id = payments.payment_method_id)")
    if "user_id" not in payment_columns:
        _copy("payments", "user_id", "(SELECT user_id FROM orders WHERE orders.id = payments.order_id)")
    if "provider_transaction_id" in payment_columns:
        _copy("payments", "provider_reference", '"provider_transaction_id"')
    if "metadata_json" in payment_columns:
        _copy("payments", "checkout_url", "metadata_json ->> 'checkout_url'")
    _set_not_null("payments", "method_code")
    _set_not_null("payments", "user_id")
    _ensure_fk("payments", "order_id", "orders", "RESTRICT", "fk_payments_order_id_orders")
    _ensure_fk("payments", "user_id", "users", "RESTRICT", "fk_payments_user_id_users")
    _ensure_index("payments", "ix_payments_method_code", ["method_code"])
    _ensure_index("payments", "ix_payments_provider_reference", ["provider_reference"])
    _ensure_check("payments", "ck_payment_amount_nonneg", "amount >= 0")

    # Webhook event storage is idempotent within a provider namespace.
    if not inspector.has_table("payment_webhook_events"):
        op.create_table(
            "payment_webhook_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("provider", sa.String(40), nullable=False),
            sa.Column("event_id", sa.String(120), nullable=False),
            sa.Column("event_type", sa.String(60), nullable=False),
            sa.Column("payload", postgresql.JSONB(), nullable=False),
            sa.Column("outcome", sa.String(120)),
            sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint("provider", "event_id", name="uq_payment_webhook_provider_event"),
        )
    else:
        event_columns = _columns("payment_webhook_events")
        _add_column("payment_webhook_events", "outcome", sa.String(120))
        _add_column("payment_webhook_events", "received_at", sa.DateTime(timezone=True))
        if "created_at" in event_columns:
            _copy("payment_webhook_events", "received_at", '"created_at"')
        _set_not_null("payment_webhook_events", "received_at")
        unique_constraints = _inspector().get_unique_constraints("payment_webhook_events")
        event_only = [u for u in unique_constraints if u.get("column_names") == ["event_id"]]
        for constraint in event_only:
            op.drop_constraint(constraint["name"], "payment_webhook_events", type_="unique")
        uniques = _inspector().get_unique_constraints("payment_webhook_events")
        if not any(u.get("column_names") == ["provider", "event_id"] for u in uniques):
            op.create_unique_constraint("uq_payment_webhook_provider_event", "payment_webhook_events",
                                        ["provider", "event_id"])

    # Refund additions retain legacy transaction IDs/timestamps and ownership.
    _add_column("refunds", "provider_reference", sa.String(120))
    _add_column("refunds", "created_by", sa.Integer())
    _add_column("refunds", "completed_at", sa.DateTime(timezone=True))
    refund_columns = _columns("refunds")
    if "provider_refund_id" in refund_columns:
        _copy("refunds", "provider_reference", '"provider_refund_id"')
    if "processed_at" in refund_columns:
        _copy("refunds", "completed_at", '"processed_at"')
    if "requested_by_user_id" in refund_columns:
        _copy("refunds", "created_by", '"requested_by_user_id"')
    refund_fks = _inspector().get_foreign_keys("refunds")
    if not any(fk.get("constrained_columns") == ["created_by"] for fk in refund_fks):
        op.create_foreign_key("fk_refunds_created_by_users", "refunds", "users", ["created_by"], ["id"],
                              ondelete="SET NULL")
    _ensure_check("refunds", "ck_refund_amount_positive", "amount > 0")

    # Never infer a return quantity for a legacy row that lacks it. The preflight
    # above guarantees the table is empty for that legacy schema at this point.
    _add_column("return_requests", "return_number", sa.String(30))
    _add_column("return_requests", "estimated_refund", sa.Numeric(12, 2), nullable=False, server_default="0")
    _add_column("return_requests", "refund_id", sa.Integer())
    if "description" in _columns("return_requests"):
        description = _columns("return_requests")["description"]
        if not description["nullable"]:
            op.alter_column("return_requests", "description", nullable=True)
    op.execute(sa.text("UPDATE return_requests SET return_number = 'RET-LEGACY-' || id::text WHERE return_number IS NULL"))
    _set_not_null("return_requests", "return_number")
    _ensure_index("return_requests", "ix_return_requests_return_number", ["return_number"], unique=True)
    _ensure_fk("return_requests", "order_id", "orders", "RESTRICT", "fk_return_requests_order_id_orders")
    if not _inspector().has_table("return_items"):
        return_item_id_type = _columns("order_items")["id"]["type"]
        op.create_table(
            "return_items",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("return_id", _columns("return_requests")["id"]["type"], nullable=False),
            sa.Column("order_item_id", return_item_id_type, nullable=False),
            sa.Column("quantity", sa.Integer(), nullable=False),
            sa.CheckConstraint("quantity > 0", name="ck_return_item_qty_positive"),
            sa.ForeignKeyConstraint(["return_id"], ["return_requests.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["order_item_id"], ["order_items.id"], ondelete="RESTRICT"),
        )
        op.create_index("ix_return_items_return_id", "return_items", ["return_id"])
        op.create_index("ix_return_items_order_item_id", "return_items", ["order_item_id"])

    # Fill a single legacy return link only when the legacy schema carries an
    # explicit quantity. Ambiguous populated databases were stopped above.
    if "quantity" in return_columns and "order_item_id" in return_columns:
        op.execute(sa.text("""
            INSERT INTO return_items (return_id, order_item_id, quantity)
            SELECT id, order_item_id, quantity FROM return_requests
            WHERE order_item_id IS NOT NULL AND quantity > 0
              AND NOT EXISTS (SELECT 1 FROM return_items ri WHERE ri.return_id = return_requests.id)
        """))
    if "return_request_id" in refund_columns:
        duplicates = op.get_bind().execute(sa.text("""
            SELECT count(*) FROM (
                SELECT return_request_id FROM refunds WHERE return_request_id IS NOT NULL
                GROUP BY return_request_id HAVING count(*) > 1
            ) conflicts
        """)).scalar_one()
        if duplicates:
            raise RuntimeError("Multiple legacy refunds exist for a return; map them explicitly before upgrading.")
        op.execute(sa.text("""
            UPDATE return_requests rr SET refund_id = r.id FROM refunds r
            WHERE r.return_request_id = rr.id AND rr.refund_id IS NULL
        """))
    _ensure_index("return_requests", "ix_return_requests_refund_id", ["refund_id"])
    if not any(fk.get("constrained_columns") == ["refund_id"] for fk in _inspector().get_foreign_keys("return_requests")):
        op.create_foreign_key("fk_return_requests_refund_id_refunds", "return_requests", "refunds",
                              ["refund_id"], ["id"], ondelete="SET NULL")

    # Preserve existing evidence on installations that used the older table name.
    if not _inspector().has_table("return_images"):
        op.create_table(
            "return_images",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("return_id", _columns("return_requests")["id"]["type"], nullable=False),
            sa.Column("url", sa.String(500), nullable=False),
            sa.Column("storage_public_id", sa.String(255)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.ForeignKeyConstraint(["return_id"], ["return_requests.id"], ondelete="CASCADE"),
        )
        op.create_index("ix_return_images_return_id", "return_images", ["return_id"])
    if _inspector().has_table("return_request_images"):
        op.execute(sa.text("""
            INSERT INTO return_images (id, return_id, url, storage_public_id)
            SELECT id, return_request_id, url, storage_public_id FROM return_request_images
            WHERE NOT EXISTS (SELECT 1 FROM return_images ri WHERE ri.id = return_request_images.id)
        """))
        op.execute(sa.text("""
            SELECT setval(
                pg_get_serial_sequence('return_images', 'id'),
                COALESCE((SELECT max(id) FROM return_images), 1),
                EXISTS (SELECT 1 FROM return_images)
            )
        """))


def downgrade():
    raise RuntimeError(
        "Order/payment/return compatibility fields may contain canonical data with no lossless legacy representation. "
        "Downgrade requires a reviewed data export and operator-approved rollback plan."
    )
