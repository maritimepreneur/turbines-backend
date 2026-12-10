"""allow free-text team members

Revision ID: 51bc8e3f2a10
Revises: a934bf1d6e20
Create Date: 2026-12-11 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = "51bc8e3f2a10"
down_revision = "a934bf1d6e20"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("teams", sa.Column("team_lead_name", sa.String(), nullable=True))
    op.add_column("team_members", sa.Column("employee_name", sa.String(), nullable=True))
    op.alter_column(
        "team_members",
        "employee_id",
        existing_type=sa.Integer(),
        nullable=True,
    )


def downgrade():
    connection = op.get_bind()
    members_without_employee = connection.execute(
        sa.text("SELECT COUNT(*) FROM team_members WHERE employee_id IS NULL")
    ).scalar()
    leads_without_employee = connection.execute(
        sa.text(
            "SELECT COUNT(*) FROM teams "
            "WHERE team_lead_employee_id IS NULL AND team_lead_name IS NOT NULL"
        )
    ).scalar()
    if members_without_employee or leads_without_employee:
        raise RuntimeError(
            "Cannot downgrade while free-text team members or leads exist."
        )

    op.alter_column(
        "team_members",
        "employee_id",
        existing_type=sa.Integer(),
        nullable=False,
    )
    op.drop_column("team_members", "employee_name")
    op.drop_column("teams", "team_lead_name")
