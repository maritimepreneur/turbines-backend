import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen


class GoogleFormsIntegrationError(Exception):
    def __init__(self, message, status_code=502):
        super().__init__(message)
        self.status_code = status_code


def _configuration():
    required = {
        "GOOGLE_OAUTH_CLIENT_ID": os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
        "GOOGLE_OAUTH_CLIENT_SECRET": os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
        "GOOGLE_OAUTH_REFRESH_TOKEN": os.getenv("GOOGLE_OAUTH_REFRESH_TOKEN"),
        "GOOGLE_FORM_URL": os.getenv("GOOGLE_FORM_URL"),
    }
    missing = [key for key, value in required.items() if not value]
    if missing:
        raise GoogleFormsIntegrationError(
            "Google Forms API belum dikonfigurasi. Isi environment backend: "
            + ", ".join(missing),
            503,
        )
    return required


def _get_form_id(form_url):
    parsed = urlparse(form_url)
    if parsed.scheme != "https" or parsed.hostname not in {
        "docs.google.com",
        "forms.gle",
    }:
        raise GoogleFormsIntegrationError(
            "GOOGLE_FORM_URL harus berupa link Google Forms HTTPS yang valid.",
            503,
        )

    match = re.search(r"/forms/d/(?:e/)?([^/]+)", parsed.path)
    if not match:
        raise GoogleFormsIntegrationError(
            "Link Google Form tidak memuat Form ID yang dapat dibaca. "
            "Gunakan link responder docs.google.com/forms/d/e/.../viewform.",
            503,
        )
    return match.group(1)


def _google_error_details(detail):
    try:
        payload = json.loads(detail)
    except json.JSONDecodeError:
        return None, detail

    error = payload.get("error")
    if isinstance(error, dict):
        reasons = []
        status = error.get("status")
        if isinstance(status, str) and status:
            reasons.append(status)
        error_details = error.get("details", [])
        legacy_errors = error.get("errors", [])
        if not isinstance(error_details, list):
            error_details = []
        if not isinstance(legacy_errors, list):
            legacy_errors = []
        for item in error_details + legacy_errors:
            if isinstance(item, dict):
                reason = item.get("reason")
                if isinstance(reason, str) and reason and reason not in reasons:
                    reasons.append(reason)
        message = error.get("message")
        return ", ".join(reasons) or None, message if isinstance(message, str) else detail

    if isinstance(error, str):
        description = payload.get("error_description")
        return error, description if isinstance(description, str) else detail

    return None, detail


def _read_google_json(url, access_token=None, body=None, headers=None):
    request_headers = {"Accept": "application/json"}
    if access_token:
        request_headers["Authorization"] = f"Bearer {access_token}"
    if headers:
        request_headers.update(headers)

    request = Request(url, data=body, headers=request_headers)
    try:
        with urlopen(request, timeout=20) as result:
            return json.loads(result.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        reason, detail = _google_error_details(detail)

        if error.code == 400 and (reason == "invalid_grant" or "invalid_grant" in detail):
            raise GoogleFormsIntegrationError(
                "Google OAuth refresh token tidak berlaku. Hubungkan ulang akun Google.",
                502,
            ) from error
        if error.code in {401, 403}:
            is_token_request = (
                urlparse(url).hostname == "oauth2.googleapis.com"
                and urlparse(url).path == "/token"
            )
            reason_detail = f" ({reason})" if reason else ""
            provider_detail = f" Detail Google: {detail}" if detail else ""
            if is_token_request:
                message = (
                    "Google menolak refresh-token request"
                    f"{reason_detail}. Pastikan refresh token dan OAuth client "
                    f"berasal dari client yang sama.{provider_detail}"
                )
            else:
                message = (
                    "Google Forms API menolak akses"
                    f"{reason_detail}. Periksa scope OAuth dan akses akun ke form."
                    f"{provider_detail}"
                )
            raise GoogleFormsIntegrationError(
                message,
                403,
            ) from error
        raise GoogleFormsIntegrationError(
            f"Google Forms API gagal ({error.code}): {detail}",
            502,
        ) from error
    except URLError as error:
        raise GoogleFormsIntegrationError(
            f"Tidak dapat terhubung ke Google Forms API: {error.reason}",
            502,
        ) from error
    except json.JSONDecodeError as error:
        raise GoogleFormsIntegrationError(
            "Google Forms API mengembalikan respons JSON yang tidak valid.",
            502,
        ) from error


def _get_access_token(config):
    body = urlencode(
        {
            "client_id": config["GOOGLE_OAUTH_CLIENT_ID"],
            "client_secret": config["GOOGLE_OAUTH_CLIENT_SECRET"],
            "refresh_token": config["GOOGLE_OAUTH_REFRESH_TOKEN"],
            "grant_type": "refresh_token",
        }
    ).encode("utf-8")
    token_payload = _read_google_json(
        "https://oauth2.googleapis.com/token",
        body=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    access_token = token_payload.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise GoogleFormsIntegrationError(
            "Google OAuth tidak mengembalikan access token. Hubungkan ulang akun Google.",
            502,
        )
    return access_token


def _question_titles(items):
    titles = {}
    for item in items or []:
        question = item.get("questionItem", {}).get("question", {})
        question_id = question.get("questionId")
        title = item.get("title")
        if question_id and title:
            titles[question_id] = title

        group = item.get("questionGroupItem", {})
        for grouped_question in group.get("questions", []):
            grouped_id = grouped_question.get("questionId")
            grouped_title = grouped_question.get("title") or title
            if grouped_id and grouped_title:
                titles[grouped_id] = grouped_title
    return titles


def _answer_value(answer):
    text_answers = answer.get("textAnswers", {}).get("answers", [])
    if text_answers:
        return ", ".join(
            entry.get("value", "") for entry in text_answers if entry.get("value")
        )

    file_answers = answer.get("fileUploadAnswers", {}).get("answers", [])
    if file_answers:
        return ", ".join(
            entry.get("fileName") or entry.get("fileId", "")
            for entry in file_answers
            if entry.get("fileName") or entry.get("fileId")
        )

    return ""


def _normalize_title(title):
    normalized = re.sub(r"[^\w\s]", " ", title.strip().lower())
    return re.sub(r"\s+", " ", normalized).strip()


def _find_answer(answers, exact_titles=(), title_parts=()):
    normalized_exact = {_normalize_title(title) for title in exact_titles}
    for answer in answers:
        if _normalize_title(answer["question"]) in normalized_exact and answer["value"]:
            return answer["value"]

    for answer in answers:
        title = _normalize_title(answer["question"])
        if any(part in title for part in title_parts) and answer["value"]:
            return answer["value"]
    return ""


def _find_name_answer(answers):
    name = _find_answer(
        answers,
        exact_titles=(
            "Nama",
            "Nama Lengkap",
            "Nama Mahasiswa",
            "Nama Pendaftar",
            "Nama Sesuai KTP",
            "Name",
            "Full Name",
            "Applicant Name",
            "Student Name",
        ),
        title_parts=(
            "nama lengkap",
            "nama mahasiswa",
            "nama pendaftar",
            "nama sesuai ktp",
            "full name",
            "applicant name",
            "student name",
        ),
    )
    if name:
        return name

    unrelated_name_fields = (
        "nama ibu",
        "nama ayah",
        "nama orang tua",
        "nama wali",
        "nama sekolah",
        "nama universitas",
        "nama institusi",
        "nama perusahaan",
        "nama fakultas",
        "nama pasangan",
    )
    for answer in answers:
        title = _normalize_title(answer["question"])
        if (
            title.startswith("nama ")
            and answer["value"]
            and not any(field in title for field in unrelated_name_fields)
        ):
            return answer["value"]
    return ""


def _map_response(form_response, titles, form_title, responder_uri):
    answer_rows = []
    for question_id, answer in form_response.get("answers", {}).items():
        answer_rows.append(
            {
                "question": titles.get(question_id, f"Pertanyaan {question_id}"),
                "value": _answer_value(answer),
            }
        )

    respondent_email = form_response.get("respondentEmail", "")
    email = respondent_email or _find_answer(
        answer_rows,
        exact_titles=("Email Aktif", "Email"),
        title_parts=("email",),
    )

    return {
        "id": form_response.get("responseId", ""),
        "name": _find_name_answer(answer_rows) or "Nama belum diisi",
        "email": email,
        "whatsapp": _find_answer(
            answer_rows,
            exact_titles=("Nomor WhatsApp", "WhatsApp"),
            title_parts=("whatsapp", "nomor telepon", "nomor hp"),
        ),
        "program": _find_answer(
            answer_rows,
            exact_titles=("Jalur Beasiswa", "Program Beasiswa"),
            title_parts=("jalur beasiswa", "program beasiswa"),
        ),
        "submittedAt": form_response.get(
            "lastSubmittedTime", form_response.get("createTime", "")
        ),
        "formTitle": form_title,
        "formUrl": responder_uri,
        "answers": answer_rows,
    }


def get_google_form_responses():
    config = _configuration()
    form_id = _get_form_id(config["GOOGLE_FORM_URL"])
    access_token = _get_access_token(config)
    encoded_form_id = quote(form_id, safe="")

    form = _read_google_json(
        f"https://forms.googleapis.com/v1/forms/{encoded_form_id}",
        access_token=access_token,
    )
    title = form.get("info", {}).get("title", "Google Form")
    responder_uri = form.get("responderUri", config["GOOGLE_FORM_URL"])
    titles = _question_titles(form.get("items", []))

    applicants = []
    page_token = None
    while True:
        query = {"pageSize": 500}
        if page_token:
            query["pageToken"] = page_token
        url = (
            f"https://forms.googleapis.com/v1/forms/{encoded_form_id}/responses?"
            f"{urlencode(query)}"
        )
        page = _read_google_json(url, access_token=access_token)
        applicants.extend(
            _map_response(item, titles, title, responder_uri)
            for item in page.get("responses", [])
        )
        page_token = page.get("nextPageToken")
        if not page_token:
            break

    applicants.sort(key=lambda item: item["submittedAt"], reverse=True)
    return {
        "form": {"title": title, "url": responder_uri},
        "totalResponses": len(applicants),
        "applicants": applicants,
    }
