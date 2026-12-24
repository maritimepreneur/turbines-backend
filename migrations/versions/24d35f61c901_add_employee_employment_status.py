"""Add an HR-managed status to employees."""

from alembic import op
import sqlalchemy as sa


revision = "24d35f61c901"
down_revision = "ea21f73c4b90"
branch_labels = None
depends_on = None


employee_status_enum = sa.Enum(
    "ACTIVE",
    "LEAVE",
    "RESIGNED",
    "TERMINATED",
    name="employee_status_enum",
)


def upgrade():
    employee_status_enum.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "employees",
        sa.Column(
            "employment_status",
            employee_status_enum,
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
    )


def downgrade():
    op.drop_column("employees", "employment_status")
    employee_status_enum.drop(op.get_bind(), checkfirst=True)
