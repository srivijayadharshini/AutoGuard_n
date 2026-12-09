
from html import escape

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.notification_repository import (
    NotificationRepository,
)
from app.services.appointment_action_token_service import (
    AppointmentActionTokenService,
)
from app.services.email_service import (
    EmailDeliveryError,
    EmailService,
)


class NotificationDeliveryService:

    @staticmethod
    def _build_service_centre_email(notification, token: str, reply_token: str):
        settings = get_settings()

        base_url = settings.APP_BASE_URL.rstrip("/")

        if not base_url.startswith(("http://", "https://")):
            raise ValueError(
                "APP_BASE_URL must be an absolute HTTP or HTTPS URL."
            )

        action_url = (
            f"{base_url}/api/v1/appointments/"
            f"actions/service-centre/{token}"
        )

        safe_subject = escape(notification.subject)
        safe_message = escape(notification.message)
        safe_url = escape(action_url, quote=True)

        html_message = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>{safe_subject}</title>
        </head>
        <body style="
            margin: 0;
            padding: 24px;
            background-color: #f4f6f8;
            font-family: Arial, sans-serif;
        ">
            <div style="
                max-width: 650px;
                margin: 0 auto;
                padding: 28px;
                background-color: #ffffff;
                border-radius: 10px;
            ">
                <h2 style="color: #174a7e;">
                    AutoGuard Service Preparation
                </h2>

                <div style="
                    white-space: pre-wrap;
                    line-height: 1.6;
                    color: #333333;
                ">{safe_message}</div>

                <div style="
                    margin: 28px 0;
                    text-align: center;
                ">
                    <a href="{safe_url}"
                       style="
                           display: inline-block;
                           padding: 14px 28px;
                           background-color: #1677d2;
                           color: #ffffff;
                           text-decoration: none;
                           font-weight: bold;
                           border-radius: 6px;
                       ">
                        Accept Appointment
                    </a>
                </div>

                <p style="font-size: 13px; color: #666666;">
                    Please review the appointment details before accepting.
                    Opening the link will not accept the appointment;
                    you must confirm on the following page.
                </p>

                <p style="font-size: 12px; color: #777777;">
                    This secure action link expires after
                    {settings.APPOINTMENT_ACTION_TOKEN_EXPIRY_MINUTES} minutes
                    and can only be used once.
                </p>

                <div style="margin-top: 20px; padding: 14px; background: #f4f6f8;">
                    <strong>Reply directly to this email:</strong>
                    <p>To accept, reply with: ACCEPT {escape(reply_token)}</p>
                    <p>To reject, reply with: REJECT {escape(reply_token)}</p>
                    <p style="font-size: 12px; color: #777777;">
                        Email replies are verified against the registered
                        service-centre email and are single-use.
                    </p>
                </div>

                <hr style="border: 0; border-top: 1px solid #eeeeee;">

                <p style="font-size: 12px; color: #777777;">
                    AutoGuard Autonomous Maintenance System
                </p>
            </div>
        </body>
        </html>
        """

        plain_text = (
            notification.message
            + "\n\nACCEPT APPOINTMENT\n"
            + action_url
            + "\n\nThis link is single-use and expires after "
            + str(settings.APPOINTMENT_ACTION_TOKEN_EXPIRY_MINUTES)
            + " minutes.\n\n"
            + "To respond by email, reply with exactly one of these commands:\n"
            + "ACCEPT " + reply_token + "\n"
            + "REJECT " + reply_token + "\n"
            + "Replies are accepted only from the registered service-centre email."
        )

        return plain_text, html_message

    @staticmethod
    def process_next(db: Session) -> dict:
        """
        Claim and process one eligible notification.

        Service-centre notifications receive a single-use
        appointment acceptance link.

        Email delivery errors are scheduled for retry.
        Database errors are allowed to propagate.
        """

        notification = NotificationRepository.claim_next(db)

        if notification is None:
            return {
                "processed": False,
                "message": "No eligible pending notifications.",
            }

        try:
            if (
                notification.notification_type == "service_preparation"
                and notification.appointment_id is not None
            ):
                raw_token = AppointmentActionTokenService.issue_token(
                    db,
                    notification.appointment_id,
                )
                reply_token = AppointmentActionTokenService.issue_token(
                    db,
                    notification.appointment_id,
                    action_type=(
                        AppointmentActionTokenService
                        .ACTION_SERVICE_CENTRE_EMAIL_REPLY
                    ),
                )

                plain_text, html_message = (
                    NotificationDeliveryService._build_service_centre_email(
                        notification,
                        raw_token,
                        reply_token,
                    )
                )

                EmailService.send_email(
                    recipient_email=notification.recipient_email,
                    subject=notification.subject,
                    message=plain_text,
                    html_message=html_message,
                )

            elif (
                notification.notification_type == "service_alert"
                and notification.appointment_id is not None
            ):
                reply_token = AppointmentActionTokenService.issue_token(
                    db,
                    notification.appointment_id,
                    action_type=(
                        AppointmentActionTokenService
                        .ACTION_OWNER_EMAIL_REPLY
                    ),
                )
                reply_message = (
                    notification.message
                    + "\n\nReply directly to this email with exactly one command:"
                    + "\nACCEPT " + reply_token
                    + "\nREJECT " + reply_token
                    + "\n\nReplies are accepted only from the registered "
                    "vehicle owner's email address. The token is single-use."
                )
                EmailService.send_email(
                    recipient_email=notification.recipient_email,
                    subject=notification.subject,
                    message=reply_message,
                )

            else:
                EmailService.send_email(
                    recipient_email=notification.recipient_email,
                    subject=notification.subject,
                    message=notification.message,
                )

        except EmailDeliveryError as exc:
            NotificationRepository.mark_failed(
                db,
                notification,
                str(exc),
            )

            return {
                "processed": True,
                "notification_id": notification.id,
                "status": notification.status,
                "error": str(exc),
            }

        # Keep database persistence outside the email exception handler.
        NotificationRepository.mark_sent(db, notification)

        return {
            "processed": True,
            "notification_id": notification.id,
            "status": "sent",
        }

    @staticmethod
    def process_batch(
        db: Session,
        limit: int = 10,
    ) -> list[dict]:
        """
        Process up to the requested number of eligible notifications.
        """

        if limit < 1 or limit > 100:
            raise ValueError(
                "Batch limit must be between 1 and 100."
            )

        results = []

        for _ in range(limit):
            result = NotificationDeliveryService.process_next(db)

            if not result["processed"]:
                break

            results.append(result)

        return results
