"""Add origin institution and motivation essay to formdata.

Revision ID: c19a7e4f2b61
Revises: f0be6d91c4a8
"""
from alembic import op
import sqlalchemy as sa


revision = "c19a7e4f2b61"
down_revision = "f0be6d91c4a8"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("formdata", sa.Column("asal_instansi", sa.String(), nullable=True))
    op.add_column("formdata", sa.Column("esai_motivasi", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("formdata", "esai_motivasi")
    op.drop_column("formdata", "asal_instansi")
