"""add employee audit columns

Revision ID: 5c2ae5a46b7e
Revises: 90dab5be1834
Create Date: 2026-08-07 13:21:35.180716

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "5c2ae5a46b7e"
down_revision: Union[str, Sequence[str], None] = "90dab5be1834"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add audit columns to employees table."""

    op.add_column(
        "employees",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )

    op.add_column(
        "employees",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=True,
        ),
    )

    op.add_column(
        "employees",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=True,
        ),
    )


def downgrade() -> None:
    """Remove audit columns from employees table."""

    op.drop_column("employees", "updated_at")
    op.drop_column("employees", "created_at")
    op.drop_column("employees", "is_active")
    