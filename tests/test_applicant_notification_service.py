import os
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from app.services.applicant_notification_service import (
    ApplicantNotificationService,
    _normalize_whatsapp_number,
    format_interview_datetime,
)
from app.services.formdata_service import FormDataService


class FakeSession:
    def __init__(self, applicant):
        self.applicant = applicant

    def query(self, model):
        return FakeQuery(self.applicant)

    def commit(self):
        pass

    def refresh(self, applicant):
        pass


class FakeQuery:
    def __init__(self, applicant):
        self.applicant = applicant

    def filter(self, expression):
        return self

    def first(self):
        return self.applicant


class ApplicantNotificationServiceTests(unittest.TestCase):
    def test_whatsapp_requires_opt_in_even_when_provider_is_configured(self):
        applicant = SimpleNamespace(
            id=3,
            nama_lengkap="Applicant",
            nomor_whatsapp="081234567890",
            whatsapp_notifications_opt_in=False,
        )
        provider_settings = {
            "WHATSAPP_ACCESS_TOKEN": "test-token",
            "WHATSAPP_PHONE_NUMBER_ID": "123",
            "WHATSAPP_API_VERSION": "v22.0",
            "WHATSAPP_TEMPLATE_NAME": "training_interview_update",
        }
        with patch.dict(os.environ, provider_settings, clear=True):
            with patch("app.services.applicant_notification_service.urlopen") as send:
                result = ApplicantNotificationService()._send_whatsapp(
                    applicant,
                    "Interview schedule updated",
                )

        self.assertEqual(result["status"], "not_opted_in")
        send.assert_not_called()

    def test_indonesian_local_number_is_normalized_to_e164_digits(self):
        with patch.dict(os.environ, {"WHATSAPP_DEFAULT_COUNTRY_CODE": "62"}):
            self.assertEqual(_normalize_whatsapp_number("0812 3456-7890"), "6281234567890")

    def test_interview_time_is_formatted_in_jakarta_time(self):
        interview_time = datetime(2026, 12, 31, 5, 0, tzinfo=timezone.utc)

        self.assertEqual(
            format_interview_datetime(interview_time),
            "31 Desember 2026 pukul 12:00 WIB",
        )

    def test_scheduling_interview_sends_report_for_changed_schedule(self):
        applicant = SimpleNamespace(
            id=3,
            status="Invited",
            selection_status=None,
            interview_datetime=None,
            interviewer_name=None,
            nama_lengkap="Applicant",
            email_aktif="applicant@example.com",
            nomor_whatsapp="081234567890",
            whatsapp_notifications_opt_in=False,
            updated_by=None,
            to_dict=lambda: {"id": 3},
        )
        service = FormDataService(FakeSession(applicant))
        scheduled_time = datetime(2026, 12, 31, 5, 0, tzinfo=timezone.utc)
        expected_report = {
            "email": {"status": "sent"},
            "whatsapp": {"status": "not_opted_in"},
        }

        with patch("app.services.formdata_service.get_jwt_identity", return_value=7):
            with patch(
                "app.services.formdata_service.ApplicantNotificationService.notify_update",
                return_value=expected_report,
            ) as notify:
                body, status_code = service.schedule_interview(
                    3,
                    {
                        "interview_datetime": scheduled_time.isoformat(),
                        "interviewer_name": "Interviewer",
                    },
                )

        self.assertEqual(status_code, 200)
        self.assertEqual(body["notifications"], expected_report)
        notify.assert_called_once()


if __name__ == "__main__":
    unittest.main()
