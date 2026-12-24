"""Add an optional gender field to employee profiles."""

from alembic import op
import sqlalchemy as sa


revision = "f52a1c93d6e0"
down_revision = "a9c33ce6021e"
branch_labels = None
depends_on = None


employee_gender_enum = sa.Enum(
    "MALE",
    "FEMALE",
    name="employee_gender_enum",
)


def upgrade():
    employee_gender_enum.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "employees",
        sa.Column("gender", employee_gender_enum, nullable=True),
    )


def downgrade():
    op.drop_column("employees", "gender")
    employee_gender_enum.drop(op.get_bind(), checkfirst=True)
