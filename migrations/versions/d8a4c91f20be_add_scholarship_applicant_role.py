"""Add a dedicated role for scholarship applicants."""

from alembic import op


revision = "d8a4c91f20be"
down_revision = "c19a7e4f2b61"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "ALTER TYPE user_role_enum "
            "ADD VALUE IF NOT EXISTS 'SCHOLARSHIP_APPLICANT'"
        )


def downgrade():
    # PostgreSQL enum values cannot be safely removed after they may be in use.
    pass
