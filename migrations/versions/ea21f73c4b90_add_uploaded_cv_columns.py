"""Store uploaded scholarship CV PDFs in form data."""

from alembic import op
import sqlalchemy as sa


revision = "ea21f73c4b90"
down_revision = "d8a4c91f20be"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("formdata", sa.Column("cv_filename", sa.String(), nullable=True))
    op.add_column("formdata", sa.Column("cv_file_data", sa.LargeBinary(), nullable=True))


def downgrade():
    op.drop_column("formdata", "cv_file_data")
    op.drop_column("formdata", "cv_filename")
