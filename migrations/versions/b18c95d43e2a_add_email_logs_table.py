"""Add audit logs for SMTP email notifications."""

from alembic import op
import sqlalchemy as sa


revision = "b18c95d43e2a"
down_revision = "f7a1b2c3d4e5"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "email_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("recipient_email", sa.String(), nullable=True),
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("reference_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_email_logs_event_reference_id",
        "email_logs",
        ["event_type", "reference_id", "id"],
    )


def downgrade():
    op.drop_index("ix_email_logs_event_reference_id", table_name="email_logs")
    op.drop_table("email_logs")
