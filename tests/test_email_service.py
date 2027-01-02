import os
import unittest
from unittest.mock import patch

import app.models.custom_roles
from app.services.email_service import EmailService
from app.services.formdata_service import FormDataService


class FakeSession:
    def __init__(self):
        self.added = []

    def add(self, item):
        self.added.append(item)

    def commit(self):
        pass

    def rollback(self):
        raise AssertionError("Unexpected email log rollback")


class EmailServiceTests(unittest.TestCase):
    def test_sends_html_and_plain_text_over_starttls_and_logs_success(self):
        session = FakeSession()
        smtp_settings = {
            "SMTP_ENABLED": "true",
            "SMTP_HOST": "smtp.example.com",
            "SMTP_PORT": "587",
            "SMTP_USER": "mailer@example.com",
            "SMTP_PASSWORD": "test-password",
            "SMTP_FROM_NAME": "Turbines",
            "SMTP_FROM_EMAIL": "noreply@example.com",
            "SMTP_USE_TLS": "true",
            "SMTP_USE_SSL": "false",
        }

        with patch.dict(os.environ, smtp_settings, clear=True):
            with patch("app.services.email_service.smtplib.SMTP") as smtp_factory:
                client = smtp_factory.return_value.__enter__.return_value
                client.send_message.return_value = {}
                result = EmailService(session).send(
                    "applicant@example.com",
                    "Pendaftaran diterima",
                    "FOUNDATION_REGISTERED",
                    17,
                    ["Halo, pendaftaran Anda sudah diterima."],
                )

        self.assertEqual(result, {"status": "sent"})
        smtp_factory.assert_called_once_with("smtp.example.com", 587, timeout=10)
        client.starttls.assert_called_once()
        client.login.assert_called_once_with("mailer@example.com", "test-password")
        message = client.send_message.call_args.args[0]
        self.assertIn(
            "sudah diterima",
            message.get_body(preferencelist=("plain",)).get_content(),
        )
        self.assertEqual(
            message.get_body(preferencelist=("html",)).get_content_subtype(),
            "html",
        )
        self.assertEqual(session.added[0].status, "SENT")

    def test_smtp_failure_is_logged_and_does_not_escape(self):
        session = FakeSession()
        smtp_settings = {
            "SMTP_ENABLED": "true",
            "SMTP_HOST": "smtp.example.com",
            "SMTP_FROM_EMAIL": "noreply@example.com",
            "SMTP_PASSWORD": "test-password",
            "SMTP_USE_TLS": "true",
        }

        with patch.dict(os.environ, smtp_settings, clear=True):
            with patch(
                "app.services.email_service.smtplib.SMTP",
                side_effect=OSError("SMTP unavailable"),
            ):
                result = EmailService(session).send(
                    "applicant@example.com",
                    "Pendaftaran diterima",
                    "FOUNDATION_REGISTERED",
                    17,
                    ["Pendaftaran diterima."],
                )

        self.assertEqual(result, {"status": "failed"})
        self.assertEqual(session.added[0].status, "FAILED")
        self.assertIn("SMTP unavailable", session.added[0].error_message)

    def test_missing_gmail_credentials_are_reported_before_connecting(self):
        session = FakeSession()
        with patch.dict(
            os.environ,
            {"SMTP_HOST": "smtp.gmail.com"},
            clear=True,
        ):
            with patch("app.services.email_service.smtplib.SMTP") as smtp_factory:
                result = EmailService(session).send(
                    "applicant@example.com",
                    "Pendaftaran diterima",
                    "FOUNDATION_REGISTERED",
                    17,
                    ["Pendaftaran diterima."],
                )

        self.assertEqual(result, {"status": "failed"})
        self.assertIn(
            "SMTP_USER/SMTP_USERNAME dan/atau SMTP_FROM_EMAIL",
            session.added[0].error_message,
        )
        self.assertIn("SMTP_PASSWORD", session.added[0].error_message)
        smtp_factory.assert_not_called()

    def test_foundation_events_are_only_emitted_for_foundation_programs(self):
        previous = {
            "status": "Pending",
            "selection_status": None,
            "interview_datetime": None,
            "interviewer_name": None,
        }
        applicant = type("Applicant", (), {
            "pendaftaran": "Foundation",
            "status": "Invited",
            "selection_status": None,
        })()
        self.assertEqual(
            FormDataService._foundation_event_type(applicant, previous),
            "FOUNDATION_INVITED",
        )

        applicant.pendaftaran = "Blue Carbon"
        self.assertIsNone(FormDataService._foundation_event_type(applicant, previous))

    def test_scheduled_foundation_email_is_resent_when_schedule_changes(self):
        previous = {
            "status": "Scheduled",
            "selection_status": None,
            "interview_datetime": None,
            "interviewer_name": "Interviewer",
        }
        applicant = type("Applicant", (), {
            "pendaftaran": "Foundation",
            "status": "Scheduled",
            "selection_status": None,
            "interview_datetime": "2027-01-02T10:00:00",
            "interviewer_name": "Interviewer",
        })()

        self.assertEqual(
            FormDataService._foundation_event_type(applicant, previous),
            "FOUNDATION_SCHEDULED",
        )


if __name__ == "__main__":
    unittest.main()
