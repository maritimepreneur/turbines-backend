from flask_restx import fields, Model
from app.schemas.base_schema import BaseSchema


class FormDataSchema(BaseSchema):

    @classmethod
    def get_schema(cls, namespace: Model):
        return namespace.model("FormDataResponse", {
            **BaseSchema.get_schema(namespace),

            "data": fields.Nested(namespace.model("FormData", {
                "id": fields.Integer,
                "batch_number": fields.Integer,
                "timestamp": fields.DateTime,
                "nama_lengkap": fields.String,
                "nomor_whatsapp": fields.String,
                "nik": fields.String,
                "nim": fields.String,
                "tempat_lahir": fields.String,
                "tanggal_lahir": fields.String,
                "jenis_kelamin": fields.String,
                "agama": fields.String,
                "kewarganegaraan": fields.String,
                "status_pernikahan": fields.String,
                "email_aktif": fields.String,
                "nomor_telepon": fields.String,
                "alamat_lengkap": fields.String,
                "alamat_ktp": fields.String,
                "domisili": fields.String,
                "provinsi": fields.String,
                "kota_kabupaten": fields.String,
                "kecamatan": fields.String,
                "kelurahan_desa": fields.String,
                "kode_pos": fields.String,
                "jenjang_pendidikan": fields.String,
                "pendaftaran": fields.String,
                "fakultas": fields.String,
                "prodi": fields.String,
                "kelas_semester": fields.String,
                "tahun_masuk": fields.String,
                "tahun_ajaran": fields.String,
                "status_pendidikan": fields.String,
                "instansi_pendidikan_akhir": fields.String,
                "asal_instansi": fields.String,
                "link_cv": fields.String,
                "cv_filename": fields.String,
                "esai_motivasi": fields.String,

                "is_email_sent": fields.Boolean,
                "whatsapp_notifications_opt_in": fields.Boolean,
                "interview_datetime": fields.DateTime,
                "interviewer_name": fields.String,

                "status": fields.String,
                "selection_status": fields.String(
                    enum=["Eligible", "Ineligible"]
                ),

                "meta": fields.Nested(namespace.model("Meta", {
                    "created_at": fields.String,
                    "updated_at": fields.String,
                    "created_by": fields.Integer,
                    "updated_by": fields.Integer,
                }))
            }, ordered=True))

        }, ordered=True)

    @classmethod
    def post_schema(cls, namespace: Model):

        return namespace.model("FormDataPostRequest", {

            "batch_number": fields.Integer(required=True),

            "timestamp": fields.DateTime(
                required=True,
                description="Submission time"
            ),

            "nama_lengkap": fields.String(required=True),
            "nomor_whatsapp": fields.String(required=True),
            "nik": fields.String(required=False),
            "nim": fields.String(required=False),

            "tempat_lahir": fields.String(required=True),
            "tanggal_lahir": fields.String(required=False),

            "jenis_kelamin": fields.String(
                required=True,
                enum=["Laki-laki", "Perempuan"]
            ),
            "agama": fields.String(required=False),
            "kewarganegaraan": fields.String(required=False),
            "status_pernikahan": fields.String(required=False),
            "email_aktif": fields.String(required=False),
            "whatsapp_notifications_opt_in": fields.Boolean(
                required=False,
                default=False,
                description="Applicant consent to receive WhatsApp interview updates",
            ),
            "nomor_telepon": fields.String(required=False),

            "alamat_ktp": fields.String(required=True),
            "domisili": fields.String(required=True),
            "alamat_lengkap": fields.String(required=False),
            "provinsi": fields.String(required=False),
            "kota_kabupaten": fields.String(required=False),
            "kecamatan": fields.String(required=False),
            "kelurahan_desa": fields.String(required=False),
            "kode_pos": fields.String(required=False),

            "pendaftaran": fields.String(required=True),
            "prodi": fields.String(required=True),
            "jenjang_pendidikan": fields.String(required=False),
            "fakultas": fields.String(required=False),
            "kelas_semester": fields.String(required=False),
            "tahun_masuk": fields.String(required=False),
            "tahun_ajaran": fields.String(required=False),

            "status_pendidikan": fields.String(required=True),

            "instansi_pendidikan_akhir": fields.String(required=True),
            "asal_instansi": fields.String(required=False),

            "link_cv": fields.String(required=True),
            "esai_motivasi": fields.String(required=False),

        }, ordered=True)


    @classmethod
    def filter_schema(cls, namespace: Model):

        return namespace.model("FormDataFilterRequest", {

            "page_size": fields.Integer(default=25),

            "page_number": fields.Integer(default=1),

            "search": fields.String(
                description="Search by nama_lengkap or nomor_whatsapp"
            ),

            "selection_status": fields.String(
                enum=["Eligible", "Ineligible"]
            ),

            "sort_by": fields.String(default="id"),

            "sort_order": fields.String(
                enum=["ASC", "DESC"],
                default="DESC"
            )

        }, ordered=True)

    @classmethod
    def pipeline_status_schema(cls, namespace: Model):
        return namespace.model("FormDataPipelineStatusRequest", {
            "status": fields.String(
                required=True,
                enum=[
                    "Registered",
                    "Eligible",
                    "Invited",
                    "Scheduled",
                    "Needs Review",
                    "Done",
                ]
            )
        }, ordered=True)

    @classmethod
    def notification_preferences_schema(cls, namespace: Model):
        return namespace.model("ApplicantNotificationPreferencesRequest", {
            "whatsapp_notifications_opt_in": fields.Boolean(required=True)
        }, ordered=True)

    @classmethod
    def filter_response_schema(cls, namespace: Model):

        item_model = namespace.model("FormDataFilterItem", {

            "id": fields.Integer,
            "batch_number": fields.Integer,
            "timestamp": fields.DateTime,

            "nama_lengkap": fields.String,
            "nomor_whatsapp": fields.String,

            "pendaftaran": fields.String,

            "status": fields.String,
            "selection_status": fields.String

        }, ordered=True)

        return namespace.model("FormDataFilterResponse", {

            **BaseSchema.get_schema(namespace),

            "data": fields.Nested(namespace.model("FormDataFilterData", {

                "list": fields.List(fields.Nested(item_model)),

                "pagination": fields.Nested(namespace.model("FormDataPagination", {

                    "current_page": fields.Integer,
                    "page_size": fields.Integer,
                    "total_pages": fields.Integer,
                    "total_items": fields.Integer

                }))

            }))

        }, ordered=True)