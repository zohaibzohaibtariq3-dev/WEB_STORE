"""add otp fields to password_reset_tokens

Revision ID: 9c4e7f1b2a10
Revises: 12bff918c4d3
Create Date: 2026-12-12 04:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "9c4e7f1b2a10"
down_revision: Union[str, None] = "12bff918c4d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "password_reset_tokens",
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "password_reset_tokens",
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "password_reset_tokens",
        sa.Column("reset_token_hash", sa.String(length=64), nullable=True),
    )
    op.create_unique_constraint(
        "uq_password_reset_tokens_reset_token_hash",
        "password_reset_tokens",
        ["reset_token_hash"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_password_reset_tokens_reset_token_hash",
        "password_reset_tokens",
        type_="unique",
    )
    op.drop_column("password_reset_tokens", "reset_token_hash")
    op.drop_column("password_reset_tokens", "verified_at")
    op.drop_column("password_reset_tokens", "attempts")
