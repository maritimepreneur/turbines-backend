"""Milestone 1 employee dual registration and optional profile fields."""

from alembic import op
import sqlalchemy as sa


revision = "c4d8e1f2a610"
down_revision = "b7e2c8a9d451"
branch_labels = None
depends_on = None


approval_enum = sa.Enum(
    "PENDING",
    "ACTIVE",
    "REJECTED",
    name="user_approval_status_enum",
)


def upgrade():
    approval_enum.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "users",
        sa.Column(
            "approval_status",
            approval_enum,
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
    )

    with op.batch_alter_table("employees") as batch_op:
        batch_op.alter_column("nickname", existing_type=sa.String(), nullable=True)
        batch_op.alter_column("residence_address", existing_type=sa.String(), nullable=True)
        batch_op.alter_column("permanent_address", existing_type=sa.String(), nullable=True)
        batch_op.alter_column("birth_place", existing_type=sa.String(), nullable=True)
        batch_op.alter_column("birth_date", existing_type=sa.Date(), nullable=True)
        batch_op.alter_column("religion", existing_type=sa.Enum("ISLAM", "CHRISTIANITY", "HINDUISM", "BUDDHISM", "CONFUCIANISM", "OTHER", name="employee_religion_enum"), nullable=True)
        batch_op.alter_column("blood_type", existing_type=sa.Enum("A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-", name="employee_blood_enum"), nullable=True)
        batch_op.alter_column("nationality", existing_type=sa.String(), nullable=True)
        batch_op.alter_column("ktp", existing_type=sa.String(), nullable=True)
        batch_op.alter_column("phone", existing_type=sa.String(), nullable=True)
        batch_op.alter_column("whatsapp", existing_type=sa.String(), nullable=True)


def downgrade():
    op.execute("UPDATE employees SET nickname = employee_code WHERE nickname IS NULL")
    op.execute("UPDATE employees SET residence_address = '-' WHERE residence_address IS NULL")
    op.execute("UPDATE employees SET permanent_address = '-' WHERE permanent_address IS NULL")
    op.execute("UPDATE employees SET birth_place = '-' WHERE birth_place IS NULL")
    op.execute("UPDATE employees SET birth_date = '2000-01-01' WHERE birth_date IS NULL")
    op.execute("UPDATE employees SET religion = 'OTHER' WHERE religion IS NULL")
    op.execute("UPDATE employees SET blood_type = 'O+' WHERE blood_type IS NULL")
    op.execute("UPDATE employees SET nationality = 'Indonesia' WHERE nationality IS NULL")
    op.execute("UPDATE employees SET ktp = '-' WHERE ktp IS NULL")
    op.execute("UPDATE employees SET phone = '-' WHERE phone IS NULL")
    op.execute("UPDATE employees SET whatsapp = '-' WHERE whatsapp IS NULL")

    with op.batch_alter_table("employees") as batch_op:
        batch_op.alter_column("nickname", existing_type=sa.String(), nullable=False)
        batch_op.alter_column("residence_address", existing_type=sa.String(), nullable=False)
        batch_op.alter_column("permanent_address", existing_type=sa.String(), nullable=False)
        batch_op.alter_column("birth_place", existing_type=sa.String(), nullable=False)
        batch_op.alter_column("birth_date", existing_type=sa.Date(), nullable=False)
        batch_op.alter_column("religion", existing_type=sa.Enum("ISLAM", "CHRISTIANITY", "HINDUISM", "BUDDHISM", "CONFUCIANISM", "OTHER", name="employee_religion_enum"), nullable=False)
        batch_op.alter_column("blood_type", existing_type=sa.Enum("A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-", name="employee_blood_enum"), nullable=False)
        batch_op.alter_column("nationality", existing_type=sa.String(), nullable=False)
        batch_op.alter_column("ktp", existing_type=sa.String(), nullable=False)
        batch_op.alter_column("phone", existing_type=sa.String(), nullable=False)
        batch_op.alter_column("whatsapp", existing_type=sa.String(), nullable=False)

    op.drop_column("users", "approval_status")
    approval_enum.drop(op.get_bind(), checkfirst=True)
