"""Add the interviewer name to scholarship applications."""

from alembic import op
import sqlalchemy as sa


revision = "d9a41c7f30b2"
down_revision = "f52a1c93d6e0"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "formdata",
        sa.Column("interviewer_name", sa.String(), nullable=True),
    )


def downgrade():
    op.drop_column("formdata", "interviewer_name")
