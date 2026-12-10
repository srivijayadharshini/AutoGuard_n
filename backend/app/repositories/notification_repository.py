
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.models.notification import Notification


class NotificationRepository:

    @staticmethod
    def create(
        db: Session,
        notification_data: dict,
        commit: bool = True
    ) -> Notification:

        idempotency_key = notification_data.get("idempotency_key")

        if idempotency_key:
            existing_notification = db.scalar(
                select(Notification).where(
                    Notification.idempotency_key == idempotency_key
                )
            )

            if existing_notification is not None:
                return existing_notification

        notification = Notification(**notification_data)

        try:
            db.add(notification)
            db.flush()

            if commit:
                db.commit()
                db.refresh(notification)

            return notification

        except Exception:
            db.rollback()

            if idempotency_key:
                existing_notification = db.scalar(
                    select(Notification).where(
                        Notification.idempotency_key == idempotency_key
                    )
                )

                if existing_notification is not None:
                    return existing_notification

            raise

    @staticmethod
    def get_by_id(
        db: Session,
        notification_id: int
    ) -> Notification | None:

        statement = select(Notification).where(
            Notification.id == notification_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_by_appointment(
        db: Session,
        appointment_id: int
    ) -> list[Notification]:

        statement = (
            select(Notification)
            .where(Notification.appointment_id == appointment_id)
            .order_by(Notification.created_at.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_by_recipient(
        db: Session,
        recipient_email: str
    ) -> list[Notification]:

        statement = (
            select(Notification)
            .where(Notification.recipient_email == recipient_email)
            .order_by(Notification.created_at.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_pending(
        db: Session,
        limit: int = 50
    ) -> list[Notification]:

        now = datetime.now(timezone.utc)

        statement = (
            select(Notification)
            .where(
                Notification.status == "pending",
                Notification.attempt_count < Notification.max_attempts,
                or_(
                    Notification.next_retry_at.is_(None),
                    Notification.next_retry_at <= now
                )
            )
            .order_by(Notification.created_at.asc())
            .limit(limit)
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def claim_next(
        db: Session
    ) -> Notification | None:
        """
        Atomically claim one eligible notification.

        The attempt counter increases only when the conditional
        claim succeeds.
        """

        now = datetime.now(timezone.utc)

        eligibility = (
            Notification.status == "pending",
            Notification.attempt_count < Notification.max_attempts,
            or_(
                Notification.next_retry_at.is_(None),
                Notification.next_retry_at <= now
            )
        )

        try:
            statement = (
                select(Notification.id)
                .where(*eligibility)
                .order_by(Notification.created_at.asc())
                .limit(1)
            )

            notification_id = db.scalar(statement)

            if notification_id is None:
                return None

            claim_statement = (
                update(Notification)
                .where(
                    Notification.id == notification_id,
                    *eligibility
                )
                .values(
                    status="sending",
                    attempt_count=Notification.attempt_count + 1,
                    last_attempt_at=now,
                    error_message=None
                )
                .execution_options(synchronize_session=False)
            )

            result = db.execute(claim_statement)

            if result.rowcount != 1:
                db.rollback()
                return None

            db.commit()

            # Reload the committed row rather than relying on
            # stale objects in the SQLAlchemy identity map.
            return db.scalar(
                select(Notification)
                .where(Notification.id == notification_id)
                .execution_options(populate_existing=True)
            )

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def mark_sent(
        db: Session,
        notification: Notification
    ) -> Notification:

        try:
            notification.status = "sent"
            notification.sent_at = datetime.now(timezone.utc)
            notification.error_message = None
            notification.next_retry_at = None

            db.commit()
            db.refresh(notification)

            return notification

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def recover_stale_claims(
        db: Session,
        timeout_minutes: int = 10
    ) -> int:
        """
        Recover notifications left in sending state
        after a worker interruption.
        """

        if timeout_minutes < 1:
            raise ValueError("Timeout must be at least 1 minute.")

        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=timeout_minutes)

        try:
            failed_statement = (
                update(Notification)
                .where(
                    Notification.status == "sending",
                    Notification.last_attempt_at <= cutoff,
                    Notification.attempt_count >= Notification.max_attempts
                )
                .values(
                    status="failed",
                    next_retry_at=None,
                    error_message=(
                        "Delivery abandoned after maximum attempts "
                        "following a stale worker claim."
                    )
                )
                .execution_options(synchronize_session=False)
            )

            failed_result = db.execute(failed_statement)

            pending_statement = (
                update(Notification)
                .where(
                    Notification.status == "sending",
                    Notification.last_attempt_at <= cutoff,
                    Notification.attempt_count < Notification.max_attempts
                )
                .values(
                    status="pending",
                    next_retry_at=now,
                    error_message="Recovered after stale delivery claim."
                )
                .execution_options(synchronize_session=False)
            )

            pending_result = db.execute(pending_statement)

            db.commit()

            return failed_result.rowcount + pending_result.rowcount

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def mark_failed(
        db: Session,
        notification: Notification,
        error_message: str
    ) -> Notification:

        try:
            if notification.attempt_count >= notification.max_attempts:
                notification.status = "failed"
                notification.next_retry_at = None

            else:
                notification.status = "pending"

                delay_seconds = min(
                    60 * (2 ** (notification.attempt_count - 1)),
                    3600
                )

                notification.next_retry_at = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=delay_seconds)
                )

            notification.error_message = error_message
            notification.sent_at = None

            db.commit()
            db.refresh(notification)

            return notification

        except Exception:
            db.rollback()
            raise


    @staticmethod
    def retry_failed(
        db: Session,
        notification_id: int,
    ) -> Notification | None:
        """
        Requeue one failed notification for one additional attempt.
        Existing attempt history is preserved.
        """

        try:
            notification = NotificationRepository.get_by_id(
                db,
                notification_id,
            )

            if notification is None or notification.status != "failed":
                return None

            notification.max_attempts = (
                notification.attempt_count + 1
            )
            notification.status = "pending"
            notification.next_retry_at = datetime.now(timezone.utc)
            notification.error_message = (
                "Manually requeued for one additional delivery attempt."
            )

            db.commit()
            db.refresh(notification)

            return notification

        except Exception:
            db.rollback()
            raise
