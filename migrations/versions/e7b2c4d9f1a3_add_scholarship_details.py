"""Add quota, benefits, eligibility, and reference_url to scholarship."""

from alembic import op
import sqlalchemy as sa


revision = "e7b2c4d9f1a3"
down_revision = "d9a41c7f30b2"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "scholarship",
        sa.Column("quota", sa.Integer(), nullable=True, server_default="0"),
    )
    op.add_column(
        "scholarship",
        sa.Column("benefits", sa.JSON(), nullable=True),
    )
    op.add_column(
        "scholarship",
        sa.Column("eligibility", sa.JSON(), nullable=True),
    )
    op.add_column(
        "scholarship",
        sa.Column("reference_url", sa.String(), nullable=True),
    )


def downgrade():
    op.drop_column("scholarship", "reference_url")
    op.drop_column("scholarship", "eligibility")
    op.drop_column("scholarship", "benefits")
    op.drop_column("scholarship", "quota")
