import re
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, asc, func
from datetime import datetime
from flask_jwt_extended import get_jwt, get_jwt_identity

from app.models.formdata import FormData, SelectionStatus
from app.models.registration import Registration
from app.models.scholarship import Scholarship, ScholarshipStatus
from app.models.training_batch import TrainingBatch
from app.models.training_program import TrainingProgram
from app.services.applicant_notification_service import (
    ApplicantNotificationService,
    format_interview_datetime,
)
from app.services.email_service import EmailService
from app.services.base_service import BaseService
from app.utils import response

MAX_CV_SIZE_BYTES = 10 * 1024 * 1024


def _read_cv_upload(uploaded_file):
    from werkzeug.utils import secure_filename

    filename = secure_filename(uploaded_file.filename or "")
    if not filename.lower().endswith(".pdf"):
        return None, None, "CV harus berupa file PDF."

    file_data = uploaded_file.read(MAX_CV_SIZE_BYTES + 1)
    if not file_data:
        return None, None, "File CV kosong."
    if len(file_data) > MAX_CV_SIZE_BYTES:
        return None, None, "Ukuran CV maksimal 10 MB."
    if not file_data.startswith(b"%PDF-"):
        return None, None, "Isi file CV bukan dokumen PDF yang valid."

    return filename, file_data, None


def _extract_batch_number(label):
    if not label:
        return None
    match = re.search(r"\d+", str(label))
    if not match:
        return None
    num = int(match.group(0))
    return num if num > 0 else None


class FormDataService(BaseService):

    def __init__(self, db: Session):
        super().__init__(db, FormData)

    @staticmethod
    def _selection_status_value(value):
        return value.value if isinstance(value, SelectionStatus) else value

    @staticmethod
    def _snapshot_notification_fields(form):
        return {
            "status": form.status,
            "selection_status": FormDataService._selection_status_value(
                form.selection_status
            ),
            "interview_datetime": form.interview_datetime,
            "interviewer_name": form.interviewer_name,
        }

    def _notification_changes(self, form, previous):
        changes = []
        if previous["status"] != form.status:
            changes.append(f"Status pendaftaran: {form.status}")

        selection_status = self._selection_status_value(form.selection_status)
        if previous["selection_status"] != selection_status and selection_status:
            changes.append(f"Hasil seleksi: {selection_status}")

        if (
            previous["interview_datetime"] != form.interview_datetime
            or previous["interviewer_name"] != form.interviewer_name
        ):
            changes.append(
                "Jadwal interview: "
                f"{format_interview_datetime(form.interview_datetime)}; "
                f"pewawancara: {form.interviewer_name or 'belum ditentukan'}"
            )
        return changes

    def _add_notification_report(self, result, form, previous):
        changes = self._notification_changes(form, previous)
        if changes:
            email_report = {"status": "not_required"}
            event_type = self._foundation_event_type(form, previous)
            if event_type:
                email_report = EmailService(self.db).send_foundation_event(
                    form,
                    event_type,
                )
            result["notifications"] = ApplicantNotificationService().notify_update(
                form,
                "Interview dan seleksi",
                changes,
                email_report=email_report,
            )

    @staticmethod
    def _foundation_event_type(form, previous):
        if "foundation" not in (getattr(form, "pendaftaran", "") or "").strip().lower():
            return None

        old_status = (previous["status"] or "").strip().lower()
        new_status = (form.status or "").strip().lower()
        old_selection = (previous["selection_status"] or "").strip().lower()
        new_selection = FormDataService._selection_status_value(form.selection_status)
        new_selection = (new_selection or "").strip().lower()

        if new_status == "invited" and old_status != "invited":
            return "FOUNDATION_INVITED"
        schedule_changed = (
            previous["interview_datetime"] != form.interview_datetime
            or previous["interviewer_name"] != form.interviewer_name
        )
        if new_status == "scheduled" and (
            old_status != "scheduled" or schedule_changed
        ):
            return "FOUNDATION_SCHEDULED"
        if (
            (new_status in {"eligible", "done"} or new_selection == "eligible")
            and not (
                old_status in {"eligible", "done"}
                or old_selection == "eligible"
            )
        ):
            return "FOUNDATION_ELIGIBLE"
        if (
            (new_status == "ineligible" or new_selection == "ineligible")
            and old_status != "ineligible"
            and old_selection != "ineligible"
        ):
            return "FOUNDATION_INELIGIBLE"
        return None


    def get_all_formdata(self):

        forms = (
            self.db.query(FormData)
            .order_by(desc(FormData.id))
            .all()
        )

        return {
            "message": "Success",
            "code": 200,
            "status": "success",
            "data": [f.to_dict() for f in forms]
        }

    def get_my_formdata(self):
        current_user_id = get_jwt_identity()
        forms = (
            self.db.query(FormData)
            .filter(FormData.created_by == current_user_id)
            .order_by(desc(FormData.id))
            .all()
        )

        return {
            "message": "Success",
            "code": 200,
            "status": "success",
            "data": [form.to_dict() for form in forms],
        }

    def create_formdata(self, data, cv_file=None):
        current_user_id = get_jwt_identity()
        user_role = get_jwt().get("role")
        cv_filename = None
        cv_file_data = None
        raw_whatsapp_opt_in = data.get("whatsapp_notifications_opt_in", False)
        if isinstance(raw_whatsapp_opt_in, bool):
            whatsapp_notifications_opt_in = raw_whatsapp_opt_in
        elif isinstance(raw_whatsapp_opt_in, str) and raw_whatsapp_opt_in.strip().lower() in {
            "true",
            "false",
            "1",
            "0",
            "yes",
            "no",
            "on",
            "off",
        }:
            whatsapp_notifications_opt_in = raw_whatsapp_opt_in.strip().lower() in {
                "true",
                "1",
                "yes",
                "on",
            }
        else:
            return response(400, "Persetujuan notifikasi WhatsApp tidak valid.")

        if cv_file is not None:
            cv_filename, cv_file_data, upload_error = _read_cv_upload(cv_file)
            if upload_error:
                return response(400, upload_error)

        if user_role == "SCHOLARSHIP_APPLICANT":
            active_batch = (
                self.db.query(TrainingBatch)
                .filter(TrainingBatch.is_active.is_(True))
                .first()
            )
            active_scholarships = (
                self.db.query(Scholarship)
                .filter(Scholarship.status == ScholarshipStatus.ACTIVE)
                .all()
            )
            active_programs = (
                self.db.query(TrainingProgram)
                .filter(TrainingProgram.is_active.is_(True))
                .all()
            )

            allowed_programs = {"Foundation", "Specialization", "Executive"}
            allowed_batches = set()
            if active_batch:
                allowed_batches.add(active_batch.batch_number)

            for s in active_scholarships:
                if s.name:
                    allowed_programs.add(s.name.strip())
                num = _extract_batch_number(s.batch_label)
                if num is not None:
                    allowed_batches.add(num)

            for p in active_programs:
                if p.name:
                    allowed_programs.add(p.name.strip())
                num = _extract_batch_number(p.batch_label)
                if num is not None:
                    allowed_batches.add(num)

            try:
                submitted_batch = int(data.get("batch_number"))
            except (TypeError, ValueError):
                return response(400, "Batch pendaftaran tidak valid.")
            if submitted_batch not in allowed_batches:
                return response(400, "Pendaftaran hanya tersedia untuk batch aktif.")
            data["batch_number"] = submitted_batch

            submitted_program = str(data.get("pendaftaran") or "").strip()
            if submitted_program not in allowed_programs:
                return response(400, "Jalur beasiswa yang dipilih tidak tersedia.")
            data["pendaftaran"] = submitted_program

            normalized_program = submitted_program.strip().lower()
            is_foundation = "foundation" in normalized_program
            if is_foundation:
                applicant_email = str(data.get("email_aktif") or "").strip().lower()
                already_registered = self.db.query(FormData).filter(
                    FormData.created_by == int(current_user_id),
                    FormData.pendaftaran.ilike("%foundation%"),
                ).first()
                if not already_registered and applicant_email:
                    already_registered = self.db.query(FormData).filter(
                        func.lower(FormData.email_aktif) == applicant_email,
                        FormData.pendaftaran.ilike("%foundation%"),
                    ).first()
                if already_registered:
                    return response(
                        409,
                        "Batas pendaftaran Foundation maksimal 1 kali per akun.",
                    )

            if cv_file is None:
                return response(400, "CV wajib diunggah.")

        existing = (
            self.db.query(FormData)
            .filter(FormData.nomor_whatsapp == data.get("nomor_whatsapp"))
            .first()
        )

        if existing:
            return response(400, "This WhatsApp number has already registered")

        new_form = FormData(
            batch_number=data.get("batch_number"),
            nama_lengkap=data.get("nama_lengkap"),
            nomor_whatsapp=data.get("nomor_whatsapp"),
            nik=data.get("nik"),
            nim=data.get("nim"),
            tempat_lahir=data.get("tempat_lahir"),
            tanggal_lahir=data.get("tanggal_lahir"),
            jenis_kelamin=data.get("jenis_kelamin"),
            agama=data.get("agama"),
            kewarganegaraan=data.get("kewarganegaraan"),
            status_pernikahan=data.get("status_pernikahan"),
            email_aktif=data.get("email_aktif"),
            nomor_telepon=data.get("nomor_telepon"),
            alamat_lengkap=data.get("alamat_lengkap"),
            alamat_ktp=data.get("alamat_ktp"),
            domisili=data.get("domisili"),
            provinsi=data.get("provinsi"),
            kota_kabupaten=data.get("kota_kabupaten"),
            kecamatan=data.get("kecamatan"),
            kelurahan_desa=data.get("kelurahan_desa"),
            kode_pos=data.get("kode_pos"),
            jenjang_pendidikan=data.get("jenjang_pendidikan"),
            pendaftaran=data.get("pendaftaran"),
            fakultas=data.get("fakultas"),
            prodi=data.get("prodi"),
            kelas_semester=data.get("kelas_semester"),
            tahun_masuk=data.get("tahun_masuk"),
            tahun_ajaran=data.get("tahun_ajaran"),
            status_pendidikan=data.get("status_pendidikan"),
            instansi_pendidikan_akhir=data.get("instansi_pendidikan_akhir"),
            asal_instansi=data.get("asal_instansi"),
            link_cv=data.get("link_cv") or "",
            cv_filename=cv_filename,
            cv_file_data=cv_file_data,
            esai_motivasi=data.get("esai_motivasi"),
            whatsapp_notifications_opt_in=whatsapp_notifications_opt_in,
            timestamp=datetime.utcnow(),
            status="Pending",
            created_by=current_user_id
        )

        self.db.add(new_form)
        self.db.commit()
        self.db.refresh(new_form)
        if "foundation" in (new_form.pendaftaran or "").strip().lower():
            EmailService(self.db).send_foundation_event(
                new_form,
                "FOUNDATION_REGISTERED",
            )

        return {
            "message": "Form Data created successfully",
            "code": 201,
            "status": "success",
            "data": new_form.to_dict()
        }

    def get_formdata_by_id(self, form_id):

        form = self._get_by_id(form_id)
        if not form:
            return response(404, "FormData not found", None)
        previous = self._snapshot_notification_fields(form)

        return response(200, "Success", form.to_dict())

    def get_cv_file(self, form_id):
        form = self._get_by_id(form_id)
        if not form or not form.cv_file_data:
            return None
        return form.cv_file_data, form.cv_filename or f"cv-{form.id}.pdf"

    def update_selection(self, form_id, data):

        form = self._get_by_id(form_id)

        if not form:
            return response(404, f"FormData ID {form_id} not found")

        previous = self._snapshot_notification_fields(form)
        try:
            if "selection_status" in data:
                data["selection_status"] = SelectionStatus(data["selection_status"])
        except ValueError:
            return response(400, "Invalid selection status")

        if "interview_datetime" in data:
            form.interview_datetime = data["interview_datetime"]

        data.pop("whatsapp_notifications_opt_in", None)
        data["updated_by"] = get_jwt_identity()

        result, status_code = super().update(form_id, data)
        if status_code == 200:
            self.db.refresh(form)
            self._add_notification_report(result, form, previous)
        return result, status_code

    def update_pipeline_status(self, form_id, status):
        allowed_statuses = {
            "Registered",
            "Eligible",
            "Invited",
            "Scheduled",
            "Needs Review",
            "Done",
        }
        if status not in allowed_statuses:
            return response(400, "Invalid pipeline status")

        form = self._get_by_id(form_id)
        if not form:
            return response(404, f"FormData ID {form_id} not found")
        previous = self._snapshot_notification_fields(form)
        if status == "Scheduled" and (
            not form.interview_datetime or not (form.interviewer_name or "").strip()
        ):
            return response(
                400,
                "Jadwal interview dan nama pewawancara wajib diisi sebelum status Scheduled.",
            )

        form.status = status
        if status in {"Eligible", "Done"}:
            form.selection_status = SelectionStatus.ELIGIBLE
        form.updated_by = get_jwt_identity()

        self.db.commit()
        self.db.refresh(form)

        result, status_code = response(
            200,
            "Pipeline status updated successfully",
            form.to_dict(),
        )
        self._add_notification_report(result, form, previous)
        return result, status_code

    def schedule_interview(self, form_id, data):
        form = self._get_by_id(form_id)
        if not form:
            return response(404, f"FormData ID {form_id} not found")
        previous = self._snapshot_notification_fields(form)
        if form.status.strip().lower() not in {"invited", "scheduled"}:
            return response(
                409,
                "Jadwal interview hanya dapat diatur untuk applicant berstatus Invited atau Scheduled.",
            )

        interview_datetime = data.get("interview_datetime")
        interviewer_name = data.get("interviewer_name")
        if isinstance(interview_datetime, str):
            try:
                interview_datetime = datetime.fromisoformat(
                    interview_datetime.replace("Z", "+00:00")
                )
            except ValueError:
                interview_datetime = None
        if not isinstance(interview_datetime, datetime):
            return response(400, "Jadwal interview wajib diisi dengan tanggal dan waktu yang valid.")
        if not isinstance(interviewer_name, str) or not interviewer_name.strip():
            return response(400, "Nama pewawancara wajib diisi.")

        form.interview_datetime = interview_datetime
        form.interviewer_name = interviewer_name.strip()
        form.status = "Scheduled"
        form.updated_by = get_jwt_identity()
        self.db.commit()
        self.db.refresh(form)

        result, status_code = response(
            200,
            "Interview scheduled successfully",
            form.to_dict(),
        )
        self._add_notification_report(result, form, previous)
        return result, status_code

    def update_my_whatsapp_notification_preference(self, opted_in):
        if type(opted_in) is not bool:
            return response(
                400,
                "Persetujuan notifikasi WhatsApp harus bernilai true atau false.",
            )

        current_user_id = get_jwt_identity()
        applications = (
            self.db.query(FormData)
            .filter(FormData.created_by == current_user_id)
            .all()
        )
        if not applications:
            return response(404, "Pendaftaran training course tidak ditemukan.")

        for application in applications:
            application.whatsapp_notifications_opt_in = opted_in
        self.db.commit()

        return response(
            200,
            "Preferensi notifikasi WhatsApp berhasil diperbarui.",
            {
                "whatsapp_notifications_opt_in": opted_in,
                "updated_applications": len(applications),
            },
        )

    def get_formdata_list_filter(self, payload):

        try:
            page_size = payload.get("page_size", 25)
            page_number = payload.get("page_number", 1)
            sort_by = payload.get("sort_by", "id")
            sort_order = payload.get("sort_order", "DESC")
            search_query = payload.get("search", "")
            selection_status = payload.get("selection_status")

            query = self.db.query(FormData)

            if search_query:
                query = query.filter(
                    or_(
                        FormData.nama_lengkap.ilike(f"%{search_query}%"),
                        FormData.nomor_whatsapp.ilike(f"%{search_query}%")
                    )
                )

            if selection_status:
                try:
                    query = query.filter(
                        FormData.selection_status == SelectionStatus(selection_status)
                    )
                except ValueError:
                    pass

            sort_column = getattr(FormData, sort_by) if hasattr(FormData, sort_by) else FormData.id

            query = query.order_by(
                desc(sort_column) if sort_order.upper() == "DESC" else asc(sort_column)
            )

            total_items = query.count()
            total_pages = (total_items + page_size - 1) // page_size
            offset = (page_number - 1) * page_size

            raw_data = query.offset(offset).limit(page_size).all()

            data_list = [f.to_dict() for f in raw_data]

            result = {
                "list": data_list,
                "pagination": {
                    "current_page": page_number,
                    "page_size": page_size,
                    "total_pages": total_pages,
                    "total_items": total_items
                }
            }

            return response(200, "Success", result)

        except Exception as e:
            return response(500, f"Error processing formdata filter: {str(e)}")
        
    def delete_formdata(self, form_id):

        form = self._get_by_id(form_id)

        if not form:
            return response(404, f"FormData ID {form_id} not found")

        linked_registration = (
            self.db.query(Registration.id)
            .filter(Registration.formdata_id == form_id)
            .first()
        )
        if linked_registration:
            return response(
                409,
                "Applicant cannot be deleted because it has linked registration records.",
            )

        self.db.delete(form)
        self.db.commit()

        return response(200, "FormData deleted successfully")