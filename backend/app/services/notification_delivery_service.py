
from sqlalchemy.orm import Session

from app.repositories.notification_repository import (
    NotificationRepository
)
from app.services.email_service import (
    EmailDeliveryError,
    EmailService
)


class NotificationDeliveryService:

    @staticmethod
    def process_next(db: Session) -> dict:
        """
        Claim and process one eligible notification.

        This method does not generate notifications.
        It only delivers notifications already stored in the database.
        """

        notification = NotificationRepository.claim_next(db)

        if notification is None:
            return {
                "processed": False,
                "message": "No eligible pending notifications."
            }

        try:
            EmailService.send_email(
                recipient_email=notification.recipient_email,
                subject=notification.subject,
                message=notification.message
            )

            NotificationRepository.mark_sent(
                db,
                notification
            )

            return {
                "processed": True,
                "notification_id": notification.id,
                "status": "sent"
            }

        except EmailDeliveryError as exc:
            NotificationRepository.mark_failed(
                db,
                notification,
                str(exc)
            )

            return {
                "processed": True,
                "notification_id": notification.id,
                "status": notification.status,
                "error": str(exc)
            }

    @staticmethod
    def process_batch(
        db: Session,
        limit: int = 10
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
