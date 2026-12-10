"""add free-text client name to projects

Revision ID: fd2c4a0b7e91
Revises: c81d2a7f4e90
Create Date: 2026-12-10 20:56:00
"""
from alembic import op
import sqlalchemy as sa


revision = "fd2c4a0b7e91"
down_revision = "c81d2a7f4e90"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("client_name", sa.String(), nullable=True))


def downgrade():
    op.drop_column("projects", "client_name")
