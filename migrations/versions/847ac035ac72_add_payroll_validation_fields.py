"""add payroll validation fields

Revision ID: 847ac035ac72
Revises: 04b33a58e7a4
Create Date: 2026-08-13 10:06:11.622734

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.

revision: str = "847ac035ac72"

down_revision: Union[str, Sequence[str], None] = "04b33a58e7a4"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add payroll validation audit fields."""

    op.add_column(
        "payroll_runs",
        sa.Column(
            "validated_by",
            sa.Integer(),
            nullable=True
        )
    )

    op.add_column(
        "payroll_runs",
        sa.Column(
            "validated_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.create_foreign_key(
        "fk_payroll_runs_validated_by_users",
        "payroll_runs",
        "users",
        ["validated_by"],
        ["id"]
    )


def downgrade() -> None:
    """Remove payroll validation audit fields."""

    op.drop_constraint(
        "fk_payroll_runs_validated_by_users",
        "payroll_runs",
        type_="foreignkey"
    )

    op.drop_column(
        "payroll_runs",
        "validated_at"
    )

    op.drop_column(
        "payroll_runs",
        "validated_by"
    )