"""Add scholarship applicant profile fields

Revision ID: f0be6d91c4a8
Revises: c6a9f113d2ab
Create Date: 2026-12-14

"""
from alembic import op
import sqlalchemy as sa


revision = "f0be6d91c4a8"
down_revision = "c6a9f113d2ab"
branch_labels = None
depends_on = None


PROFILE_COLUMNS = (
    "nik",
    "nim",
    "tanggal_lahir",
    "agama",
    "kewarganegaraan",
    "status_pernikahan",
    "email_aktif",
    "nomor_telepon",
    "alamat_lengkap",
    "provinsi",
    "kota_kabupaten",
    "kecamatan",
    "kelurahan_desa",
    "kode_pos",
    "jenjang_pendidikan",
    "fakultas",
    "kelas_semester",
    "tahun_masuk",
    "tahun_ajaran",
)


def upgrade():
    for column_name in PROFILE_COLUMNS:
        op.add_column("formdata", sa.Column(column_name, sa.String(), nullable=True))


def downgrade():
    for column_name in reversed(PROFILE_COLUMNS):
        op.drop_column("formdata", column_name)
