"""Make unused optional employee profile fields nullable."""

from alembic import op
import sqlalchemy as sa


revision = "a9c33ce6021e"
down_revision = "24d35f61c901"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("employees") as batch_op:
        batch_op.alter_column(
            "marital_status",
            existing_type=sa.Enum(
                "SINGLE",
                "MARRIED",
                "WIDOWED",
                "DIVORCED",
                "SEPARATED",
                name="employee_marital_enum",
            ),
            nullable=True,
        )
        batch_op.alter_column(
            "driving_license",
            existing_type=sa.String(),
            nullable=True,
        )
        batch_op.alter_column(
            "npwp",
            existing_type=sa.String(),
            nullable=True,
        )


def downgrade():
    op.execute(
        "UPDATE employees SET marital_status = 'SINGLE' "
        "WHERE marital_status IS NULL"
    )
    op.execute("UPDATE employees SET driving_license = '-' WHERE driving_license IS NULL")
    op.execute("UPDATE employees SET npwp = '-' WHERE npwp IS NULL")

    with op.batch_alter_table("employees") as batch_op:
        batch_op.alter_column(
            "marital_status",
            existing_type=sa.Enum(
                "SINGLE",
                "MARRIED",
                "WIDOWED",
                "DIVORCED",
                "SEPARATED",
                name="employee_marital_enum",
            ),
            nullable=False,
        )
        batch_op.alter_column(
            "driving_license",
            existing_type=sa.String(),
            nullable=False,
        )
        batch_op.alter_column(
            "npwp",
            existing_type=sa.String(),
            nullable=False,
        )
