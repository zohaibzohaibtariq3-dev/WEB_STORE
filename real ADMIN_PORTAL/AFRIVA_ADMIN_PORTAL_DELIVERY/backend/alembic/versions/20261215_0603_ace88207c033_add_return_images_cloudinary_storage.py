"""add return images cloudinary storage

Revision ID: ace88207c033
Revises: 9c4e7f1b2a10
Create Date: 2026-12-15 06:03:31.155229
"""

from alembic import op
import sqlalchemy as sa

revision = "ace88207c033"
down_revision = "9c4e7f1b2a10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "return_images",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("return_id", sa.Integer(), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("storage_public_id", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["return_id"],
            ["return_requests.id"],
            ondelete="CASCADE",
        ),
    )

    op.create_index(
        "ix_return_images_return_id",
        "return_images",
        ["return_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_return_images_return_id", table_name="return_images")
    op.drop_table("return_images")
