"""add_hackathon_important_dates

Revision ID: c91f3e2b7a40
Revises: aded02ffe328
Create Date: 2026-12-30 21:05:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c91f3e2b7a40"
down_revision: Union[str, None] = "aded02ffe328"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("hackathons", schema=None) as batch_op:
        batch_op.add_column(sa.Column("announced_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("result_announced_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(
            sa.Column("event_timezone", sa.String(length=64), nullable=False, server_default="UTC")
        )


def downgrade() -> None:
    with op.batch_alter_table("hackathons", schema=None) as batch_op:
        batch_op.drop_column("event_timezone")
        batch_op.drop_column("result_announced_at")
        batch_op.drop_column("announced_at")
