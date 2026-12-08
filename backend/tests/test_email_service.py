import io
import json
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

from app.services.email_service import EmailDeliveryError, EmailService


def brevo_settings():
    return SimpleNamespace(
        BREVO_API_KEY="test-secret-api-key",
        SMTP_SENDER_EMAIL="autoguard@example.com",
        SMTP_SENDER_NAME="AutoGuard",
        BREVO_API_URL="https://api.brevo.com/v3/smtp/email",
        BREVO_TIMEOUT=10,
    )


def make_http_error(body):
    return HTTPError(
        "https://api.brevo.com/v3/smtp/email",
        403,
        "Forbidden",
        hdrs=None,
        fp=io.BytesIO(body),
    )


def test_brevo_http_error_includes_structured_provider_detail(monkeypatch):
    body = json.dumps({
        "code": "unauthorized",
        "message": "API key lacks permission",
    }).encode()

    monkeypatch.setattr(
        "app.services.email_service.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(make_http_error(body)),
    )

    with pytest.raises(EmailDeliveryError) as error:
        EmailService._send_brevo(
            brevo_settings(), "recipient@example.com",
            "Test subject", "Test message", None,
        )

    assert "HTTP 403" in str(error.value)
    assert "unauthorized" in str(error.value)
    assert "API key lacks permission" in str(error.value)
    assert "test-secret-api-key" not in str(error.value)


def test_brevo_http_error_redacts_api_key_from_provider_message(monkeypatch):
    body = json.dumps({
        "code": "forbidden",
        "message": "Rejected credential test-secret-api-key",
    }).encode()

    monkeypatch.setattr(
        "app.services.email_service.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(make_http_error(body)),
    )

    with pytest.raises(EmailDeliveryError) as error:
        EmailService._send_brevo(
            brevo_settings(), "recipient@example.com",
            "Test subject", "Test message", None,
        )

    assert "[REDACTED]" in str(error.value)
    assert "test-secret-api-key" not in str(error.value)


def test_brevo_http_error_handles_non_json_body(monkeypatch):
    monkeypatch.setattr(
        "app.services.email_service.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            make_http_error(b"not-json")
        ),
    )

    with pytest.raises(EmailDeliveryError) as error:
        EmailService._send_brevo(
            brevo_settings(), "recipient@example.com",
            "Test subject", "Test message", None,
        )

    assert str(error.value) == "Brevo rejected the email request: HTTP 403."
