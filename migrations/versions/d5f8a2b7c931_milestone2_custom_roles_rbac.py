"""Milestone 2 custom roles and hybrid RBAC."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "d5f8a2b7c931"
down_revision = "c4d8e1f2a610"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "custom_roles",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "permissions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("name", name="uq_custom_role_name"),
        sa.UniqueConstraint("slug", name="uq_custom_role_slug"),
    )
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("custom_role_id", sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_users_custom_role_id",
            "custom_roles",
            ["custom_role_id"],
            ["id"],
        )


def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint(
            "fk_users_custom_role_id",
            type_="foreignkey",
        )
        batch_op.drop_column("custom_role_id")
    op.drop_table("custom_roles")
