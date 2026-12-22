"""Persist product compatibility columns."""

from alembic import op

revision = "d4a8f6c21b90"
down_revision = "b7d1c9e42f10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE products
        ADD COLUMN IF NOT EXISTS dress_style VARCHAR(50)
    """)
    op.execute("""
        ALTER TABLE products
        ADD COLUMN IF NOT EXISTS stock_quantity INTEGER NOT NULL DEFAULT 0
    """)
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_products_dress_style
        ON products (dress_style)
    """)
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'ck_products_stock_nonneg'
                  AND conrelid = 'products'::regclass
            ) THEN
                ALTER TABLE products
                ADD CONSTRAINT ck_products_stock_nonneg
                CHECK (stock_quantity >= 0);
            END IF;
        END
        $$;
    """)


def downgrade() -> None:
    # Keep compatibility columns and existing data on downgrade.
    pass
