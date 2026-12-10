"""add project time fields

Revision ID: c81d2a7f4e90
Revises: 7de661074076
Create Date: 2026-12-10 20:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = "c81d2a7f4e90"
down_revision = "7de661074076"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("start_time", sa.Time(), nullable=True))
    op.add_column("projects", sa.Column("end_time", sa.Time(), nullable=True))


def downgrade():
    op.drop_column("projects", "end_time")
    op.drop_column("projects", "start_time")
