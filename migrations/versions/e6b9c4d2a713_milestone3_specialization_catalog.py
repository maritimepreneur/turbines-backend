"""Milestone 3 Foundation/Specialization separation and 12 specialization seed."""

from alembic import op
import sqlalchemy as sa


revision = "e6b9c4d2a713"
down_revision = "d5f8a2b7c931"
branch_labels = None
depends_on = None


SPECIALIZATIONS = [
    ("Blue Business Development", "CBEc. (BizDev.)", "blue-business-development"),
    ("Blue Carbon", "CBEc. (Carb.)", "blue-carbon"),
    ("Blue Community Development", "CBEc. (CommDev.)", "blue-community-development"),
    ("Blue Circular Economy", "CBEc. (CirEc.)", "blue-circular-economy"),
    ("Blue Data Intelligence", "CBEc. (DataIntel.)", "blue-data-intelligence"),
    ("Blue Energy", "CBEc. (Ener.)", "blue-energy"),
    ("Blue Farming", "CBEc. (Farm.)", "blue-farming"),
    ("Blue Finance", "CBEc. (Fin.)", "blue-finance"),
    ("Blue Food", "CBEc. (Food.)", "blue-food"),
    ("Blue Port", "CBEc. (Port.)", "blue-port"),
    ("Blue Shipping", "CBEc. (Ship.)", "blue-shipping"),
    ("Blue Tourism", "CBEc. (Tour.)", "blue-tourism"),
]


def upgrade():
    with op.batch_alter_table("training_programs") as batch_op:
        batch_op.add_column(sa.Column("program_category", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("is_scholarship", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("acronym_title", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("slug", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("price", sa.Numeric(14, 2), nullable=True))
        batch_op.create_unique_constraint("uq_training_program_slug", ["slug"])

    with op.batch_alter_table("specialization") as batch_op:
        batch_op.add_column(sa.Column("program_category", sa.String(), nullable=False, server_default="SPECIALIZATION"))
        batch_op.add_column(sa.Column("is_scholarship", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("acronym_title", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("slug", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("price", sa.Numeric(14, 2), nullable=True))
        batch_op.create_unique_constraint("uq_specialization_slug", ["slug"])

    op.execute("""
        UPDATE training_programs
        SET program_category = 'FOUNDATION',
            is_scholarship = TRUE
        WHERE LOWER(COALESCE(name, '')) LIKE '%foundation%'
    """)

    bind = op.get_bind()
    specialization = sa.table(
        "specialization",
        sa.column("name", sa.String()),
        sa.column("description", sa.String()),
        sa.column("code", sa.String()),
        sa.column("program_category", sa.String()),
        sa.column("is_scholarship", sa.Boolean()),
        sa.column("acronym_title", sa.String()),
        sa.column("slug", sa.String()),
        sa.column("price", sa.Numeric()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    for index, (name, acronym, slug) in enumerate(SPECIALIZATIONS, start=1):
        exists = bind.execute(
            sa.text("SELECT 1 FROM specialization WHERE slug = :slug OR name = :name"),
            {"slug": slug, "name": name},
        ).first()
        if not exists:
            bind.execute(
                specialization.insert().values(
                    name=name,
                    description=f"Program pelatihan Blue Economy: {name}.",
                    code=f"SPC-{index:02d}",
                    program_category="SPECIALIZATION",
                    is_scholarship=False,
                    acronym_title=acronym,
                    slug=slug,
                    price=None,
                    created_at=sa.func.now(),
                    updated_at=sa.func.now(),
                )
            )


def downgrade():
    op.execute("""
        DELETE FROM specialization
        WHERE slug IN (
            'blue-business-development','blue-carbon','blue-community-development',
            'blue-circular-economy','blue-data-intelligence','blue-energy',
            'blue-farming','blue-finance','blue-food','blue-port','blue-shipping','blue-tourism'
        )
    """)
    with op.batch_alter_table("specialization") as batch_op:
        batch_op.drop_constraint("uq_specialization_slug", type_="unique")
        batch_op.drop_column("price")
        batch_op.drop_column("slug")
        batch_op.drop_column("acronym_title")
        batch_op.drop_column("is_scholarship")
        batch_op.drop_column("program_category")

    with op.batch_alter_table("training_programs") as batch_op:
        batch_op.drop_constraint("uq_training_program_slug", type_="unique")
        batch_op.drop_column("price")
        batch_op.drop_column("slug")
        batch_op.drop_column("acronym_title")
        batch_op.drop_column("is_scholarship")
        batch_op.drop_column("program_category")
