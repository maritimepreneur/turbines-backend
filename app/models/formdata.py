from app.database import db
from enum import Enum
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    LargeBinary,
    Enum as SQLEnum,
    false,
)
from sqlalchemy.orm import relationship
from app.models.meta.meta import Meta

class SelectionStatus(Enum):
    ELIGIBLE = "Eligible"
    INELIGIBLE = "Ineligible"

class FormData(db.Model, Meta):
    __tablename__ = "formdata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_number = Column(Integer, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    nama_lengkap = Column(String, nullable=False)
    nomor_whatsapp = Column(String, nullable=False)
    nik = Column(String, nullable=True)
    nim = Column(String, nullable=True)
    tempat_lahir = Column(String, nullable=False)
    tanggal_lahir = Column(String, nullable=True)
    jenis_kelamin = Column(String, nullable=False)
    agama = Column(String, nullable=True)
    kewarganegaraan = Column(String, nullable=True)
    status_pernikahan = Column(String, nullable=True)
    email_aktif = Column(String, nullable=True)
    nomor_telepon = Column(String, nullable=True)
    alamat_lengkap = Column(String, nullable=True)
    alamat_ktp = Column(String, nullable=False)
    domisili = Column(String, nullable=False)
    provinsi = Column(String, nullable=True)
    kota_kabupaten = Column(String, nullable=True)
    kecamatan = Column(String, nullable=True)
    kelurahan_desa = Column(String, nullable=True)
    kode_pos = Column(String, nullable=True)
    jenjang_pendidikan = Column(String, nullable=True)
    pendaftaran = Column(String, nullable=False)
    fakultas = Column(String, nullable=True)
    prodi = Column(String, nullable=False)
    kelas_semester = Column(String, nullable=True)
    tahun_masuk = Column(String, nullable=True)
    tahun_ajaran = Column(String, nullable=True)
    status_pendidikan = Column(String, nullable=False)
    instansi_pendidikan_akhir = Column(String, nullable=False)
    asal_instansi = Column(String, nullable=True)
    link_cv = Column(String, nullable=False)
    cv_filename = Column(String, nullable=True)
    cv_file_data = Column(LargeBinary, nullable=True)
    esai_motivasi = Column(Text, nullable=True)
    is_email_sent = Column(Boolean, nullable=True)
    whatsapp_notifications_opt_in = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    interview_datetime = Column(DateTime(timezone=True), nullable=True)
    interviewer_name = Column(String, nullable=True)
    status = Column(String, nullable=False)
    selection_status = Column(
        SQLEnum(SelectionStatus, name="selection_status_enum"),
        nullable=True
    )

    registration = relationship("Registration", back_populates="formdata")

    def to_dict(self):
        return {
            "id": self.id,
            "batch_number": self.batch_number,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "nama_lengkap": self.nama_lengkap,
            "nomor_whatsapp": self.nomor_whatsapp,
            "nik": self.nik,
            "nim": self.nim,
            "tempat_lahir": self.tempat_lahir,
            "tanggal_lahir": self.tanggal_lahir,
            "jenis_kelamin": self.jenis_kelamin,
            "agama": self.agama,
            "kewarganegaraan": self.kewarganegaraan,
            "status_pernikahan": self.status_pernikahan,
            "email_aktif": self.email_aktif,
            "nomor_telepon": self.nomor_telepon,
            "alamat_lengkap": self.alamat_lengkap,
            "alamat_ktp": self.alamat_ktp,
            "domisili": self.domisili,
            "provinsi": self.provinsi,
            "kota_kabupaten": self.kota_kabupaten,
            "kecamatan": self.kecamatan,
            "kelurahan_desa": self.kelurahan_desa,
            "kode_pos": self.kode_pos,
            "jenjang_pendidikan": self.jenjang_pendidikan,
            "pendaftaran": self.pendaftaran,
            "fakultas": self.fakultas,
            "prodi": self.prodi,
            "kelas_semester": self.kelas_semester,
            "tahun_masuk": self.tahun_masuk,
            "tahun_ajaran": self.tahun_ajaran,
            "status_pendidikan": self.status_pendidikan,
            "instansi_pendidikan_akhir": self.instansi_pendidikan_akhir,
            "asal_instansi": self.asal_instansi,
            "link_cv": self.link_cv,
            "cv_filename": self.cv_filename,
            "esai_motivasi": self.esai_motivasi,
            "is_email_sent": self.is_email_sent,
            "whatsapp_notifications_opt_in": self.whatsapp_notifications_opt_in,
            "interview_datetime": self.interview_datetime.isoformat() if self.interview_datetime else None,
            "interviewer_name": self.interviewer_name,
            "status": self.status,
            "selection_status": self.selection_status.value if self.selection_status else None,
            "meta": {
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "updated_at": self.updated_at.isoformat() if self.updated_at else None,
                "created_by": self.created_by,
                "updated_by": self.updated_by
            }
        }