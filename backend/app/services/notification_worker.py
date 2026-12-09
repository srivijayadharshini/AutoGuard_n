
import asyncio
import logging
import time

from app.core.database import SessionLocal
from app.core.config import get_settings
from app.repositories.notification_repository import (
    NotificationRepository
)
from app.services.notification_delivery_service import (
    NotificationDeliveryService
)
from app.services.inbound_email_service import (
    InboundEmailService,
)


logger = logging.getLogger(__name__)


class NotificationWorker:
    """
    Background worker for autonomous notification delivery.

    Each processing cycle creates its own database session.
    Synchronous database and email operations run in a worker thread
    so they do not block FastAPI's event loop.
    """

    def __init__(
        self,
        poll_interval_seconds: int = 5,
        batch_size: int = 10,
        stale_timeout_minutes: int = 10
    ):
        if poll_interval_seconds < 1:
            raise ValueError(
                "Poll interval must be at least 1 second."
            )

        if batch_size < 1 or batch_size > 100:
            raise ValueError(
                "Batch size must be between 1 and 100."
            )

        if stale_timeout_minutes < 1:
            raise ValueError(
                "Stale timeout must be at least 1 minute."
            )

        self.poll_interval_seconds = poll_interval_seconds
        self.batch_size = batch_size
        self.stale_timeout_minutes = stale_timeout_minutes
        self._last_inbound_poll = 0.0

    def process_cycle(self) -> dict:
        """
        Recover interrupted claims and process eligible notifications.
        """

        db = SessionLocal()

        try:
            recovered_count = (
                NotificationRepository.recover_stale_claims(
                    db,
                    timeout_minutes=self.stale_timeout_minutes
                )
            )

            results = NotificationDeliveryService.process_batch(
                db,
                limit=self.batch_size
            )

            settings = get_settings()
            inbound_result = None
            now = time.monotonic()

            if (
                settings.INBOUND_EMAIL_ENABLED
                and now - self._last_inbound_poll
                >= settings.INBOUND_EMAIL_POLL_INTERVAL_SECONDS
            ):
                self._last_inbound_poll = now
                inbound_result = InboundEmailService.process_inbox(db)

            return {
                "recovered_count": recovered_count,
                "processed_count": len(results),
                "results": results,
                "inbound_email": inbound_result,
            }

        finally:
            db.close()

    async def run(self, stop_event: asyncio.Event) -> None:
        """
        Run continuously until the supplied stop event is set.
        """

        logger.info("AutoGuard notification worker started.")

        try:
            while not stop_event.is_set():
                try:
                    result = await asyncio.to_thread(
                        self.process_cycle
                    )

                    if (
                        result["recovered_count"] > 0
                        or result["processed_count"] > 0
                    ):
                        logger.info(
                            "Notification cycle completed: %s",
                            result
                        )

                except Exception:
                    logger.exception(
                        "Notification worker cycle failed."
                    )

                try:
                    await asyncio.wait_for(
                        stop_event.wait(),
                        timeout=self.poll_interval_seconds
                    )
                except asyncio.TimeoutError:
                    pass

        finally:
            logger.info("AutoGuard notification worker stopped.")
