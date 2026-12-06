"""Create daily_readings

Revision ID: 0001
Revises:
Create Date: 2026-12-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "daily_readings",
        sa.Column("patient_id", sa.Integer(), primary_key=True),
        sa.Column("day", sa.Integer(), primary_key=True),
        sa.Column("steps", sa.Integer(), nullable=False),
        sa.Column("resting_hr", sa.SmallInteger(), nullable=False),
        sa.Column("sleep_hours", sa.Float(), nullable=False),
        sa.Column("pain", sa.SmallInteger(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("day >= 1", name="ck_daily_readings_day"),
        sa.CheckConstraint("steps >= 0", name="ck_daily_readings_steps"),
        sa.CheckConstraint("resting_hr BETWEEN 30 AND 200", name="ck_daily_readings_resting_hr"),
        sa.CheckConstraint("sleep_hours BETWEEN 0 AND 24", name="ck_daily_readings_sleep_hours"),
        sa.CheckConstraint("pain BETWEEN 0 AND 10", name="ck_daily_readings_pain"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("daily_readings")
