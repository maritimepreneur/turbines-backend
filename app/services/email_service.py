import html
import logging
import os
import re
import smtplib
import ssl
from decimal import Decimal, InvalidOperation
from email.message import EmailMessage
from email.utils import formataddr, parseaddr
from urllib.parse import quote

from sqlalchemy.exc import SQLAlchemyError

from app.models.email_log import EmailLog
from app.services.applicant_notification_service import format_interview_datetime


logger = logging.getLogger(__name__)


def _env_bool(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _html_email_body(title, paragraphs):
    rendered_paragraphs = []
    for paragraph in paragraphs:
        parts = []
        cursor = 0
        for match in re.finditer(r"https?://[^\s<>]+", paragraph):
            parts.append(html.escape(paragraph[cursor:match.start()]))
            url = match.group(0)
            escaped_url = html.escape(url, quote=True)
            parts.append(
                f"<a href=\"{escaped_url}\" style=\"color:#0369a1\">"
                f"{html.escape(url)}</a>"
            )
            cursor = match.end()
        parts.append(html.escape(paragraph[cursor:]))
        rendered_paragraphs.append(
            "<p style=\"margin:0 0 16px;line-height:1.6\">"
            f"{''.join(parts)}</p>"
        )
    rendered = "".join(rendered_paragraphs)
    return (
        "<!doctype html><html><body style=\"margin:0;background:#f1f5f9;"
        "font-family:Arial,sans-serif;color:#0f172a\"><table role=\"presentation\" "
        "width=\"100%\" cellspacing=\"0\" cellpadding=\"0\"><tr><td align=\"center\" "
        "style=\"padding:28px 12px\"><table role=\"presentation\" width=\"600\" "
        "style=\"max-width:600px;width:100%;background:#fff;border-radius:12px;"
        "overflow:hidden\"><tr><td style=\"background:#075985;padding:22px 28px;"
        "color:#fff;font-size:20px;font-weight:bold\">TURBINES · Maritim Muda Nusantara"
        "</td></tr><tr><td style=\"padding:28px\"><h1 style=\"margin:0 0 20px;"
        "font-size:22px\">"
        f"{html.escape(title)}</h1>{rendered}<p style=\"margin:28px 0 0;color:#64748b;"
        "font-size:13px\">Email ini dikirim otomatis oleh Turbines.</p></td></tr>"
        "</table></td></tr></table></body></html>"
    )


class EmailService:
    def __init__(self, session):
        self.session = session

    def send(self, recipient, subject, event_type, reference_id, paragraphs):
        recipient = (recipient or "").strip()
        error_message = None
        status = "FAILED"

        try:
            parsed_recipient = parseaddr(recipient)[1]
            if not parsed_recipient or parsed_recipient != recipient or any(
                character.isspace() for character in recipient
            ):
                raise ValueError("Alamat email penerima tidak valid.")

            if not _env_bool("SMTP_ENABLED", True):
                raise RuntimeError("Pengiriman SMTP dinonaktifkan.")

            host = os.getenv("SMTP_HOST", "").strip()
            port = int(os.getenv("SMTP_PORT", "587"))
            username = (os.getenv("SMTP_USER") or os.getenv("SMTP_USERNAME") or "").strip()
            password = os.getenv("SMTP_PASSWORD", "")
            sender = (
                os.getenv("SMTP_FROM_EMAIL")
                or username
            ).strip()
            username = username or sender
            missing_settings = [
                setting
                for setting, value in (
                    ("SMTP_HOST", host),
                    ("SMTP_PASSWORD", password),
                )
                if not value
            ]
            if not sender or not username:
                missing_settings.append(
                    "SMTP_USER/SMTP_USERNAME dan/atau SMTP_FROM_EMAIL"
                )
            if missing_settings:
                raise ValueError(
                    "Konfigurasi SMTP belum lengkap: "
                    + ", ".join(missing_settings)
                    + "."
                )

            use_tls = _env_bool("SMTP_USE_TLS", True)

            message = EmailMessage()
            message["Subject"] = subject
            message["From"] = formataddr(
                (os.getenv("SMTP_FROM_NAME", "Turbines Maritim Muda"), sender)
            )
            message["To"] = recipient
            message.set_content("\n\n".join(paragraphs))
            message.add_alternative(_html_email_body(subject, paragraphs), subtype="html")

            use_ssl = _env_bool("SMTP_USE_SSL", False)
            smtp_client = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
            smtp_options = {"timeout": 10}
            if use_ssl:
                smtp_options["context"] = ssl.create_default_context()
            with smtp_client(host, port, **smtp_options) as client:
                if use_tls and not use_ssl:
                    client.starttls()
                if username:
                    client.login(username, password)
                refused = client.send_message(message)
            if refused:
                raise smtplib.SMTPRecipientsRefused(refused)
            status = "SENT"
        except (OSError, RuntimeError, smtplib.SMTPException, ValueError) as error:
            error_message = str(error)[:2000]
            logger.exception(
                "Email delivery failed for event_type=%s reference_id=%s",
                event_type,
                reference_id,
            )

        self._write_log(
            recipient or None,
            subject,
            event_type,
            reference_id,
            status,
            error_message,
        )
        return {"status": status.lower()}

    def _write_log(self, recipient, subject, event_type, reference_id, status, error_message):
        try:
            self.session.add(
                EmailLog(
                    recipient_email=recipient,
                    subject=subject,
                    event_type=event_type,
                    reference_id=reference_id,
                    status=status,
                    error_message=error_message,
                )
            )
            self.session.commit()
        except SQLAlchemyError:
            self.session.rollback()
            logger.exception(
                "Could not persist email log for event_type=%s reference_id=%s",
                event_type,
                reference_id,
            )

    def send_foundation_event(self, applicant, event_type):
        name = applicant.nama_lengkap or "Pendaftar"
        paragraphs_by_event = {
            "FOUNDATION_REGISTERED": [
                f"Halo {name}, terima kasih telah mendaftar program beasiswa Foundation.",
                f"Berkas dan CV Anda untuk Batch {applicant.batch_number} telah diterima "
                "dan sedang menunggu verifikasi tim seleksi.",
            ],
            "FOUNDATION_INVITED": [
                f"Halo {name}, Anda lolos seleksi administrasi awal beasiswa Foundation.",
                "Informasi jadwal wawancara akan segera kami kirimkan.",
            ],
            "FOUNDATION_SCHEDULED": [
                f"Halo {name}, Anda diundang mengikuti wawancara beasiswa Foundation.",
                f"Jadwal: {format_interview_datetime(applicant.interview_datetime)}.",
                f"Pewawancara: {applicant.interviewer_name or 'Belum ditentukan'}.",
                "Mohon hadir tepat waktu dan siapkan informasi mengenai motivasi serta pengalaman Anda.",
            ],
            "FOUNDATION_ELIGIBLE": [
                f"Selamat {name}, Anda dinyatakan lolos seleksi beasiswa Foundation.",
                "Tim Turbines akan menghubungi Anda mengenai langkah onboarding berikutnya.",
            ],
            "FOUNDATION_INELIGIBLE": [
                f"Halo {name}, terima kasih atas partisipasi Anda dalam seleksi beasiswa Foundation.",
                "Saat ini Anda belum lolos seleksi. Kami menghargai waktu dan usaha yang telah "
                "Anda berikan. Anda dapat mempertimbangkan program reguler Specialization.",
            ],
        }
        paragraphs = paragraphs_by_event.get(event_type)
        if not paragraphs:
            raise ValueError(f"Unsupported Foundation email event: {event_type}")
        return self.send(
            applicant.email_aktif,
            f"Turbines | {event_type.replace('_', ' ').title()} Foundation",
            event_type,
            applicant.id,
            paragraphs,
        )

    def send_specialization_event(self, registration, event_type):
        details = registration.payments or {}
        specialization_name = (
            registration.specialization.name
            if registration.specialization
            else "Specialization"
        )
        participant_name = details.get("participant_name") or "Peserta"
        amount = details.get("amount")
        if amount is None and registration.specialization:
            amount = registration.specialization.price
        try:
            formatted_amount = f"Rp {Decimal(str(amount)):,.0f}" if amount is not None else None
        except (InvalidOperation, ValueError):
            formatted_amount = None

        if event_type == "SPECIALIZATION_REGISTERED":
            admin_whatsapp = re.sub(
                r"\D",
                "",
                os.getenv("NEXT_PUBLIC_ADMIN_WHATSAPP", ""),
            )
            whatsapp_message = (
                f"Nama: {participant_name}\n"
                f"Kode Pendaftaran: {registration.participant_code}\n"
                f"Spesialisasi: {specialization_name}"
            )
            whatsapp_link = (
                f"https://wa.me/{admin_whatsapp}?text={quote(whatsapp_message)}"
                if 8 <= len(admin_whatsapp) <= 15
                else None
            )
            paragraphs = [
                f"Halo {participant_name}, pendaftaran {specialization_name} berhasil dicatat.",
                f"Kode peserta: {registration.participant_code}.",
                f"Nominal tagihan: {formatted_amount}." if formatted_amount
                else "Silakan hubungi Admin untuk konfirmasi nominal tagihan.",
                "Status pembayaran: Menunggu Pembayaran. Silakan transfer ke rekening resmi "
                "perusahaan dan konfirmasi dengan mengirim bukti transfer melalui WhatsApp Admin.",
            ]
            if whatsapp_link:
                paragraphs.append(f"Konfirmasi ke WhatsApp Admin: {whatsapp_link}")
            subject = f"Turbines | Pendaftaran {specialization_name} diterima"
        elif event_type == "SPECIALIZATION_PAID":
            paragraphs = [
                f"Halo {participant_name}, pembayaran untuk {specialization_name} telah diverifikasi lunas.",
                f"Kode peserta: {registration.participant_code}.",
                "Status pendaftaran Anda kini aktif. Terima kasih telah bergabung dengan Turbines.",
            ]
            subject = f"Turbines | Pembayaran {specialization_name} terverifikasi"
        else:
            raise ValueError(f"Unsupported Specialization email event: {event_type}")

        return self.send(
            details.get("participant_email"),
            subject,
            event_type,
            registration.id,
            paragraphs,
        )

    def send_employee_approval_event(self, user, approved):
        employee_name = user.employee.full_name if user.employee else user.username
        if approved:
            role_name = (
                user.custom_role.name
                if user.custom_role and user.custom_role.is_active
                else (user.role.value if hasattr(user.role, "value") else str(user.role))
            )
            event_type = "EMPLOYEE_APPROVED"
            subject = "Turbines | Akun karyawan disetujui"
            frontend_base_url = os.getenv("FRONTEND_BASE_URL", "").strip().rstrip("/")
            paragraphs = [
                f"Halo {employee_name}, akun karyawan Anda telah disetujui Admin.",
                f"Role akun: {role_name}. Anda sekarang dapat masuk ke Turbines.",
            ]
            if frontend_base_url:
                paragraphs.append(f"Login ke Turbines: {frontend_base_url}/login")
            else:
                paragraphs.append("Silakan buka halaman Turbines untuk login.")
        else:
            event_type = "EMPLOYEE_REJECTED"
            subject = "Turbines | Status pendaftaran akun karyawan"
            paragraphs = [
                f"Halo {employee_name}, mohon maaf pendaftaran akun karyawan Anda belum dapat disetujui.",
                "Jika Anda memerlukan informasi lebih lanjut, silakan hubungi Admin Turbines.",
            ]
        return self.send(user.email, subject, event_type, user.id, paragraphs)
