
import json
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from ssl import create_default_context
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import get_settings


class EmailDeliveryError(Exception):
    """Raised when an email cannot be delivered."""


class EmailService:

    @staticmethod
    def send_email(
        recipient_email: str,
        subject: str,
        message: str,
        html_message: str | None = None,
    ) -> None:

        settings = get_settings()
        provider = settings.EMAIL_PROVIDER.strip().lower()

        if provider == "smtp":
            EmailService._send_smtp(
                settings,
                recipient_email,
                subject,
                message,
                html_message,
            )

        elif provider == "brevo":
            EmailService._send_brevo(
                settings,
                recipient_email,
                subject,
                message,
                html_message,
            )


        elif provider == "google_apps_script":
            EmailService._send_google_apps_script(
            settings,
            recipient_email,
            subject,
            message,
            html_message,
        )

        else:
            raise EmailDeliveryError(
                f"Unsupported email provider: {provider}"
            )

    @staticmethod
    def _send_brevo(
        settings,
        recipient_email: str,
        subject: str,
        message: str,
        html_message: str | None,
    ) -> None:

        if not settings.BREVO_API_KEY:
            raise EmailDeliveryError(
                "Brevo API key is not configured."
            )

        if not settings.SMTP_SENDER_EMAIL:
            raise EmailDeliveryError(
                "Email sender address is not configured."
            )

        if not settings.BREVO_API_URL.startswith("https://"):
            raise EmailDeliveryError(
                "Brevo API URL must use HTTPS."
            )

        payload = {
            "sender": {
                "name": settings.SMTP_SENDER_NAME,
                "email": settings.SMTP_SENDER_EMAIL,
            },
            "to": [
                {
                    "email": recipient_email,
                }
            ],
            "subject": subject,
            "textContent": message,
        }

        if html_message:
            payload["htmlContent"] = html_message

        request = Request(
            url=settings.BREVO_API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "api-key": settings.BREVO_API_KEY,
                "accept": "application/json",
                "content-type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=settings.BREVO_TIMEOUT,
            ) as response:

                if not 200 <= response.status < 300:
                    raise EmailDeliveryError(
                        f"Brevo API returned HTTP {response.status}."
                    )

        except HTTPError as exc:
            detail = EmailService._safe_brevo_error_detail(
                exc,
                settings.BREVO_API_KEY,
            )
            suffix = f" Details: {detail}" if detail else ""
            raise EmailDeliveryError(
                f"Brevo rejected the email request: HTTP {exc.code}.{suffix}"
            ) from exc

        except (URLError, TimeoutError, OSError) as exc:
            raise EmailDeliveryError(
                f"Brevo email delivery failed: {type(exc).__name__}"
            ) from exc

    @staticmethod
    def _safe_brevo_error_detail(exc: HTTPError, api_key: str) -> str:
        """Extract a short, safe error code/message from Brevo's JSON response."""
        try:
            raw_body = exc.read(2048).decode("utf-8", errors="replace")
            payload = json.loads(raw_body)
        except (OSError, UnicodeError, json.JSONDecodeError, AttributeError):
            return ""

        if not isinstance(payload, dict):
            return ""

        parts = []
        for field in ("code", "message"):
            value = payload.get(field)
            if isinstance(value, str) and value.strip():
                safe_value = value.strip()
                if api_key:
                    safe_value = safe_value.replace(api_key, "[REDACTED]")
                parts.append(safe_value[:300])

        return "; ".join(parts)[:500]

    @staticmethod
    def _send_smtp(
        settings,
        recipient_email: str,
        subject: str,
        message: str,
        html_message: str | None,
    ) -> None:

        if not settings.SMTP_HOST:
            raise EmailDeliveryError(
                "SMTP host is not configured."
            )

        if not settings.SMTP_SENDER_EMAIL:
            raise EmailDeliveryError(
                "SMTP sender email is not configured."
            )

        if settings.SMTP_USE_TLS and settings.SMTP_USE_SSL:
            raise EmailDeliveryError(
                "Enable either STARTTLS or SSL, not both."
            )

        email = EmailMessage()

        email["From"] = formataddr(
            (
                settings.SMTP_SENDER_NAME,
                settings.SMTP_SENDER_EMAIL,
            )
        )

        email["To"] = recipient_email
        email["Subject"] = subject
        email["Reply-To"] = settings.SMTP_SENDER_EMAIL

        email.set_content(message)

        if html_message:
            email.add_alternative(
                html_message,
                subtype="html",
            )

        try:
            if settings.SMTP_USE_SSL:

                with smtplib.SMTP_SSL(
                    settings.SMTP_HOST,
                    settings.SMTP_PORT,
                    timeout=settings.SMTP_TIMEOUT,
                    context=create_default_context(),
                ) as server:

                    if settings.SMTP_USERNAME:
                        server.login(
                            settings.SMTP_USERNAME,
                            settings.SMTP_PASSWORD,
                        )

                    server.send_message(email)

            else:

                with smtplib.SMTP(
                    settings.SMTP_HOST,
                    settings.SMTP_PORT,
                    timeout=settings.SMTP_TIMEOUT,
                ) as server:

                    server.ehlo()

                    if settings.SMTP_USE_TLS:
                        server.starttls(
                            context=create_default_context()
                        )
                        server.ehlo()

                    if settings.SMTP_USERNAME:
                        server.login(
                            settings.SMTP_USERNAME,
                            settings.SMTP_PASSWORD,
                        )

                    server.send_message(email)

        except (OSError, smtplib.SMTPException) as exc:
            raise EmailDeliveryError(
                f"Email delivery failed: {type(exc).__name__}"
            ) from exc

    @staticmethod
    def _send_google_apps_script(
        settings,
        recipient_email: str,
        subject: str,
        message: str,
        html_message: str | None,
    ) -> None:

        gateway_url = settings.GOOGLE_APPS_SCRIPT_URL.strip()
        gateway_token = settings.GOOGLE_APPS_SCRIPT_TOKEN.strip()

        if not gateway_url.startswith(
            "https://script.google.com/macros/s/"
        ):
            raise EmailDeliveryError(
                "A valid Google Apps Script HTTPS URL is not configured."
            )

        if not gateway_token:
            raise EmailDeliveryError(
                "Google Apps Script gateway token is not configured."
            )

        payload = {
            "token": gateway_token,
            "to": recipient_email,
            "subject": subject,
            "body": message,
            "html_body": html_message or message,
        }

        request = Request(
            url=gateway_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=settings.GOOGLE_APPS_SCRIPT_TIMEOUT,
            ) as response:

                response_body = response.read(4096).decode(
                    "utf-8",
                    errors="replace",
                )

                if not 200 <= response.status < 300:
                    raise EmailDeliveryError(
                        f"Google Apps Script returned HTTP {response.status}."
                    )

            result = json.loads(response_body)

            if not isinstance(result, dict) or result.get("success") is not True:
                gateway_error = (
                    result.get("error", "Unknown gateway error")
                    if isinstance(result, dict)
                    else "Invalid gateway response"
                )
                raise EmailDeliveryError(
                    f"Google Apps Script rejected the email request: {gateway_error}"
                )

        except HTTPError as exc:
            raise EmailDeliveryError(
                f"Google Apps Script returned HTTP {exc.code}."
            ) from exc

        except (URLError, TimeoutError, OSError) as exc:
            raise EmailDeliveryError(
                f"Google Apps Script delivery failed: {type(exc).__name__}"
            ) from exc

        except (json.JSONDecodeError, UnicodeError) as exc:
            raise EmailDeliveryError(
                "Google Apps Script returned an invalid response."
            ) from exc
