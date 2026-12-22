"""Validate the product schema already created by the historical core revision.

The current production database is already recorded at this revision, so this
file is only executed for clean installs and databases upgrading from ace88207c033.
The old implementation dropped legacy columns with lossy assumptions. Unsupported
legacy product layouts now stop with a clear error and are handled separately by
an additive, data-preserving migration.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("alembic.runtime.migration")

revision = "b7d1c9e42f10"
down_revision = "ace88207c033"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("dress_styles") or not inspector.has_table("products"):
        raise RuntimeError(
            "b7d1c9e42f10 expects the historical core schema. No product data was changed; "
            "prepare an explicit additive mapping for this legacy starting schema."
        )

    columns = {column["name"] for column in inspector.get_columns("products")}
    required = {"gender", "dress_style_id", "sold_count", "status"}
    missing = required - columns
    if missing:
        raise RuntimeError(
            "b7d1c9e42f10 cannot safely rewrite legacy products. Missing canonical fields: "
            f"{sorted(missing)}. No product columns were dropped; prepare an explicit mapping."
        )

    log.info(
        "b7d1c9e42f10: products and dress_styles already exist in the historical core schema; "
        "no repair operation is required."
    )


def downgrade():
    raise RuntimeError(
        "b7d1c9e42f10 replaces a historical lossy repair. A database that ran the earlier "
        "implementation cannot be losslessly restored by downgrade. Use a reviewed backup and rollback plan."
    )
