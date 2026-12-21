"""Create training batches

Revision ID: c6a9f113d2ab
Revises: 51bc8e3f2a10
Create Date: 2026-12-13

"""
from alembic import op
import sqlalchemy as sa


revision = "c6a9f113d2ab"
down_revision = "51bc8e3f2a10"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "training_batches",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("batch_number", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("batch_number", name="uq_training_batch_number"),
    )

    bind = op.get_bind()
    max_batch = 12
    if sa.inspect(bind).has_table("formdata"):
        existing_max = bind.execute(
            sa.text("SELECT COALESCE(MAX(batch_number), 0) FROM formdata")
        ).scalar()
        max_batch = max(max_batch, int(existing_max or 0))

    batch_table = sa.table(
        "training_batches",
        sa.column("batch_number", sa.Integer()),
        sa.column("is_active", sa.Boolean()),
    )
    op.bulk_insert(
        batch_table,
        [
            {"batch_number": number, "is_active": number == max_batch}
            for number in range(1, max_batch + 1)
        ],
    )


def downgrade():
    op.drop_table("training_batches")
