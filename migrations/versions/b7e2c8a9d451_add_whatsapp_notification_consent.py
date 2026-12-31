"""Add applicant WhatsApp notification consent."""

from alembic import op
import sqlalchemy as sa


revision = "b7e2c8a9d451"
down_revision = "a1c4e7f9b2d0"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "formdata",
        sa.Column(
            "whatsapp_notifications_opt_in",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade():
    op.drop_column("formdata", "whatsapp_notifications_opt_in")
