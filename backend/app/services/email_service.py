
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from ssl import create_default_context

from app.core.config import get_settings


class EmailDeliveryError(Exception):
    """Raised when an email cannot be delivered."""


class EmailService:

    @staticmethod
    def send_email(
        recipient_email: str,
        subject: str,
        message: str,
    ) -> None:

        settings = get_settings()

        if settings.EMAIL_PROVIDER.lower() != "smtp":
            raise EmailDeliveryError(
                "Unsupported email provider."
            )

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
        email.set_content(message)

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
