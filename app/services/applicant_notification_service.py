import json
import logging
import os
import re
import smtplib
from datetime import timezone
from email.message import EmailMessage
from email.utils import parseaddr
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


logger = logging.getLogger(__name__)


def _env_bool(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def format_interview_datetime(value):
    if not value:
        return "Belum ditentukan"
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    local_time = value.astimezone(ZoneInfo("Asia/Jakarta"))
    months = (
        "Januari",
        "Februari",
        "Maret",
        "April",
        "Mei",
        "Juni",
        "Juli",
        "Agustus",
        "September",
        "Oktober",
        "November",
        "Desember",
    )
    return (
        f"{local_time.day} {months[local_time.month - 1]} {local_time.year} "
        f"pukul {local_time:%H:%M} WIB"
    )


def _normalize_whatsapp_number(value):
    if not isinstance(value, str):
        return None

    number = re.sub(r"[^\d+]", "", value)
    if number.startswith("00"):
        number = f"+{number[2:]}"
    elif not number.startswith("+"):
        country_code = re.sub(r"\D", "", os.getenv("WHATSAPP_DEFAULT_COUNTRY_CODE", "62"))
        if not country_code:
            return None
        digits = number.lstrip("0")
        number = f"+{digits if digits.startswith(country_code) else country_code + digits}"

    if not re.fullmatch(r"\+[1-9]\d{7,14}", number):
        return None
    return number[1:]


class ApplicantNotificationService:
    def notify_update(self, applicant, event_label, changes):
        details = "\n".join(f"- {change}" for change in changes)
        email_body = (
            f"Halo {applicant.nama_lengkap},\n\n"
            f"Ada pembaruan terkait pendaftaran training course Anda ({event_label}):\n"
            f"{details}\n\n"
            "Silakan cek atau login kembali ke akun Turbines Anda untuk informasi lebih lanjut."
        )
        whatsapp_body = (
            f"{event_label}: {'; '.join(changes)}. "
            "Silakan cek atau login kembali ke akun Turbines Anda untuk informasi lebih lanjut."
        )

        return {
            "email": self._send_email(
                applicant,
                f"Pembaruan pendaftaran training course - {event_label}",
                email_body,
            ),
            "whatsapp": self._send_whatsapp(applicant, whatsapp_body),
        }

    def _send_email(self, applicant, subject, body):
        recipient = (applicant.email_aktif or "").strip()
        if not recipient:
            return {"status": "no_recipient"}
        parsed_recipient = parseaddr(recipient)[1]
        if (
            not parsed_recipient
            or parsed_recipient != recipient
            or any(character.isspace() for character in recipient)
        ):
            return {"status": "invalid_recipient"}

        host = os.getenv("SMTP_HOST", "").strip()
        sender = os.getenv("SMTP_FROM_EMAIL", "").strip()
        if not host or not sender:
            return {"status": "not_configured"}

        try:
            message = EmailMessage()
            message["Subject"] = subject
            message["From"] = sender
            message["To"] = recipient
            message.set_content(body)
            port = int(os.getenv("SMTP_PORT", "587"))
            use_ssl = _env_bool("SMTP_USE_SSL", False)
            use_tls = _env_bool("SMTP_USE_TLS", not use_ssl)
            client_type = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
            with client_type(host, port, timeout=10) as client:
                if use_tls and not use_ssl:
                    client.starttls()
                username = os.getenv("SMTP_USERNAME", "").strip()
                password = os.getenv("SMTP_PASSWORD", "")
                if username:
                    client.login(username, password)
                refused_recipients = client.send_message(message)
            if refused_recipients:
                logger.error(
                    "SMTP rejected applicant email for applicant_id=%s",
                    applicant.id,
                )
                return {"status": "failed"}
            return {"status": "sent"}
        except (OSError, smtplib.SMTPException, ValueError):
            logger.exception(
                "Applicant email notification failed for applicant_id=%s",
                applicant.id,
            )
            return {"status": "failed"}

    def _send_whatsapp(self, applicant, body):
        if not applicant.whatsapp_notifications_opt_in:
            return {"status": "not_opted_in"}

        token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
        phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
        api_version = os.getenv("WHATSAPP_API_VERSION", "").strip()
        template_name = os.getenv("WHATSAPP_TEMPLATE_NAME", "").strip()
        language = os.getenv("WHATSAPP_TEMPLATE_LANGUAGE", "id").strip()
        if not all((token, phone_number_id, api_version, template_name, language)):
            return {"status": "not_configured"}

        recipient = _normalize_whatsapp_number(applicant.nomor_whatsapp)
        if not recipient:
            return {"status": "invalid_recipient"}

        payload = {
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": applicant.nama_lengkap},
                            {"type": "text", "text": body[:1024]},
                        ],
                    }
                ],
            },
        }
        request = Request(
            f"https://graph.facebook.com/{quote(api_version, safe='')}/"
            f"{quote(phone_number_id, safe='')}/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=10) as response:
                result = json.loads(response.read().decode("utf-8"))
            messages = result.get("messages") if isinstance(result, dict) else None
            if (
                not isinstance(messages, list)
                or not messages
                or not isinstance(messages[0], dict)
                or not messages[0].get("id")
            ):
                logger.error(
                    "WhatsApp API returned no message ID for applicant_id=%s",
                    applicant.id,
                )
                return {"status": "failed"}
            return {"status": "sent"}
        except HTTPError as error:
            logger.error(
                "WhatsApp notification failed for applicant_id=%s with HTTP status %s",
                applicant.id,
                error.code,
            )
            return {"status": "failed"}
        except (URLError, OSError, ValueError, json.JSONDecodeError):
            logger.exception(
                "WhatsApp notification failed for applicant_id=%s",
                applicant.id,
            )
            return {"status": "failed"}
