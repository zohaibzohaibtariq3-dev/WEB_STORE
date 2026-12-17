"""auth fields and seed roles

Revision ID: 12bff918c4d3
Revises: 11f84953e168
Create Date: 2026-12-05 12:16:19.184896

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '12bff918c4d3'
down_revision: Union[str, None] = '11f84953e168'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('profile_picture_public_id', sa.String(length=255), nullable=True))

    # Reference data the app cannot work without: the two roles.
    roles = sa.table("roles", sa.column("name", sa.String), sa.column("description", sa.String))
    op.bulk_insert(roles, [
        {"name": "customer", "description": "Shopper account"},
        {"name": "admin", "description": "Store administrator"},
    ])


def downgrade() -> None:
    op.execute("DELETE FROM roles WHERE name IN ('customer', 'admin')")
    op.drop_column('users', 'profile_picture_public_id')
