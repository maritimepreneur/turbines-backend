"""Add end_date and batch_label to scholarship."""

from alembic import op
import sqlalchemy as sa


revision = "f3a9d1c2e4b5"
down_revision = "e7b2c4d9f1a3"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "scholarship",
        sa.Column("end_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "scholarship",
        sa.Column("batch_label", sa.String(), nullable=True),
    )


def downgrade():
    op.drop_column("scholarship", "batch_label")
    op.drop_column("scholarship", "end_date")
