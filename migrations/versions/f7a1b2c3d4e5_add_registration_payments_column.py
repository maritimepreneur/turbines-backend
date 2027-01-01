"""Add specialization registration payment metadata."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "f7a1b2c3d4e5"
down_revision = "e6b9c4d2a713"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("registration")}
    if "payments" not in columns:
        op.add_column(
            "registration",
            sa.Column(
                "payments",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
        )


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("registration")}
    if "payments" in columns:
        op.drop_column("registration", "payments")
