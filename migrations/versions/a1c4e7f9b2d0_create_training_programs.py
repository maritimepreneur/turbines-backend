"""Create training_programs table for editable program track cards."""

from alembic import op
import sqlalchemy as sa


revision = "a1c4e7f9b2d0"
down_revision = "f3a9d1c2e4b5"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "training_programs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("level", sa.String(), nullable=True),
        sa.Column("duration", sa.String(), nullable=True),
        sa.Column("seats", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("icon_key", sa.String(), nullable=False, server_default="graduation"),
        sa.Column("badge_color", sa.String(), nullable=False, server_default="emerald"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("highlights", sa.JSON(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("batch_label", sa.String(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("reference_url", sa.String(), nullable=True),
        sa.Column("benefits", sa.JSON(), nullable=True),
        sa.Column("eligibility", sa.JSON(), nullable=True),
        sa.Column("modules", sa.JSON(), nullable=True),
        sa.Column("selection_timeline", sa.JSON(), nullable=True),
        sa.Column("training_timeline", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade():
    op.drop_table("training_programs")
