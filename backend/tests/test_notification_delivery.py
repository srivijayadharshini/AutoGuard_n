from datetime import datetime, timedelta, timezone

import pytest

from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository
from app.services.email_service import EmailDeliveryError
from app.services.notification_delivery_service import (
    NotificationDeliveryService,
)


def create_notification(db):
    return NotificationRepository.create(
        db,
        {
            "vehicle_id": 1,
            "owner_id": 1,
            "fault_event_id": 1,
            "recipient_type": "owner",
            "recipient_email": "pytest.owner@example.com",
            "notification_type": "test_notification",
            "subject": "AutoGuard test notification",
            "message": "This is an automated delivery test.",
            "status": "pending",
            "attempt_count": 0,
            "max_attempts": 3,
        },
    )


def test_successful_delivery(db_session, monkeypatch):
    notification = create_notification(db_session)
    email_calls = []

    def mock_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        mock_send_email,
    )

    result = NotificationDeliveryService.process_next(db_session)

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert result["processed"] is True
    assert result["notification_id"] == notification.id
    assert result["status"] == "sent"
    assert updated.status == "sent"
    assert updated.attempt_count == 1
    assert updated.sent_at is not None
    assert len(email_calls) == 1


def test_email_failure_schedules_retry(db_session, monkeypatch):
    notification = create_notification(db_session)

    def mock_send_email(**kwargs):
        raise EmailDeliveryError("Simulated SMTP failure")

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        mock_send_email,
    )

    result = NotificationDeliveryService.process_next(db_session)

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert result["processed"] is True
    assert result["status"] == "pending"
    assert updated.status == "pending"
    assert updated.attempt_count == 1
    assert updated.next_retry_at is not None
    assert updated.error_message == "Simulated SMTP failure"


def test_notification_waits_until_retry_time(db_session):
    notification = create_notification(db_session)

    notification.next_retry_at = (
        datetime.now(timezone.utc) + timedelta(minutes=5)
    )
    db_session.commit()

    claimed = NotificationRepository.claim_next(db_session)

    assert claimed is None

    unchanged = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert unchanged.status == "pending"
    assert unchanged.attempt_count == 0


def test_maximum_attempts_marks_notification_failed(
    db_session,
    monkeypatch,
):
    notification = create_notification(db_session)

    notification.attempt_count = 2
    db_session.commit()

    def mock_send_email(**kwargs):
        raise EmailDeliveryError("Final simulated delivery failure")

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        mock_send_email,
    )

    result = NotificationDeliveryService.process_next(db_session)

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert result["processed"] is True
    assert result["status"] == "failed"
    assert updated.status == "failed"
    assert updated.attempt_count == 3
    assert updated.next_retry_at is None
    assert updated.error_message == "Final simulated delivery failure"


def test_stale_claim_with_attempts_remaining_is_recovered(db_session):
    notification = create_notification(db_session)

    notification.status = "sending"
    notification.attempt_count = 1
    notification.last_attempt_at = (
        datetime.now(timezone.utc) - timedelta(minutes=15)
    )
    db_session.commit()

    recovered = NotificationRepository.recover_stale_claims(
        db_session,
        timeout_minutes=10,
    )

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert recovered == 1
    assert updated.status == "pending"
    assert updated.attempt_count == 1
    assert updated.next_retry_at is not None
    assert updated.error_message == "Recovered after stale delivery claim."


def test_stale_claim_with_exhausted_attempts_is_failed(db_session):
    notification = create_notification(db_session)

    notification.status = "sending"
    notification.attempt_count = 3
    notification.last_attempt_at = (
        datetime.now(timezone.utc) - timedelta(minutes=15)
    )
    db_session.commit()

    recovered = NotificationRepository.recover_stale_claims(
        db_session,
        timeout_minutes=10,
    )

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert recovered == 1
    assert updated.status == "failed"
    assert updated.attempt_count == 3
    assert updated.next_retry_at is None
    assert "maximum attempts" in updated.error_message


def test_stale_claim_not_old_enough_is_not_recovered(db_session):
    notification = create_notification(db_session)

    notification.status = "sending"
    notification.attempt_count = 1
    notification.last_attempt_at = (
        datetime.now(timezone.utc) - timedelta(minutes=2)
    )
    db_session.commit()

    recovered = NotificationRepository.recover_stale_claims(
        db_session,
        timeout_minutes=10,
    )

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert recovered == 0
    assert updated.status == "sending"


def test_recovery_rejects_invalid_timeout(db_session):
    with pytest.raises(ValueError, match="at least 1 minute"):
        NotificationRepository.recover_stale_claims(
            db_session,
            timeout_minutes=0,
        )


@pytest.mark.parametrize("limit", [0, 101, -1])
def test_batch_rejects_invalid_limits(db_session, limit):
    with pytest.raises(ValueError, match="between 1 and 100"):
        NotificationDeliveryService.process_batch(
            db_session,
            limit=limit,
        )


def test_process_next_when_no_notifications_are_pending(db_session):
    result = NotificationDeliveryService.process_next(db_session)

    assert result == {
        "processed": False,
        "message": "No eligible pending notifications.",
    }


def test_notification_repository_lookups(db_session):
    notification = create_notification(db_session)

    assert (
        NotificationRepository.get_by_id(
            db_session,
            notification.id,
        ).id
        == notification.id
    )

    assert NotificationRepository.get_by_id(
        db_session,
        99999,
    ) is None

    recipient_notifications = (
        NotificationRepository.get_by_recipient(
            db_session,
            "pytest.owner@example.com",
        )
    )

    assert len(recipient_notifications) == 1
    assert recipient_notifications[0].id == notification.id

    assert NotificationRepository.get_by_appointment(
        db_session,
        99999,
    ) == []


def test_get_pending_excludes_future_retries(db_session):
    eligible = create_notification(db_session)
    delayed = create_notification(db_session)

    delayed.next_retry_at = (
        datetime.now(timezone.utc) + timedelta(minutes=10)
    )
    db_session.commit()

    pending = NotificationRepository.get_pending(db_session)

    pending_ids = [item.id for item in pending]

    assert eligible.id in pending_ids
    assert delayed.id not in pending_ids


def test_get_pending_respects_limit(db_session):
    create_notification(db_session)
    create_notification(db_session)
    create_notification(db_session)

    pending = NotificationRepository.get_pending(
        db_session,
        limit=2,
    )

    assert len(pending) == 2


def test_process_batch_delivers_multiple_notifications(
    db_session,
    monkeypatch,
):
    create_notification(db_session)
    create_notification(db_session)
    create_notification(db_session)

    email_calls = []

    def mock_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        mock_send_email,
    )

    results = NotificationDeliveryService.process_batch(
        db_session,
        limit=3,
    )

    assert len(results) == 3
    assert all(result["status"] == "sent" for result in results)
    assert len(email_calls) == 3


def test_process_batch_stops_when_queue_is_empty(
    db_session,
    monkeypatch,
):
    create_notification(db_session)

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        lambda **kwargs: None,
    )

    results = NotificationDeliveryService.process_batch(
        db_session,
        limit=5,
    )

    assert len(results) == 1
    assert results[0]["status"] == "sent"


def test_mark_sent_updates_notification(db_session):
    notification = create_notification(db_session)

    updated = NotificationRepository.mark_sent(
        db_session,
        notification,
    )

    assert updated.status == "sent"
    assert updated.sent_at is not None
    assert updated.error_message is None
    assert updated.next_retry_at is None


def test_mark_failed_after_attempt_limit(db_session):
    notification = create_notification(db_session)

    notification.attempt_count = 3
    db_session.commit()

    updated = NotificationRepository.mark_failed(
        db_session,
        notification,
        "Maximum attempts reached",
    )

    assert updated.status == "failed"
    assert updated.next_retry_at is None
    assert updated.error_message == "Maximum attempts reached"
    assert updated.sent_at is None


def test_mark_failed_schedules_retry(db_session):
    notification = create_notification(db_session)

    notification.attempt_count = 2
    db_session.commit()

    updated = NotificationRepository.mark_failed(
        db_session,
        notification,
        "Temporary delivery failure",
    )

    assert updated.status == "pending"
    assert updated.next_retry_at is not None
    assert updated.error_message == "Temporary delivery failure"



def test_claim_next_rolls_back_on_database_error(
    db_session,
    monkeypatch,
):
    create_notification(db_session)

    rollback_calls = []
    original_rollback = db_session.rollback

    def tracked_rollback():
        rollback_calls.append(True)
        original_rollback()

    def failing_execute(*args, **kwargs):
        raise RuntimeError("Simulated database failure")

    monkeypatch.setattr(db_session, "rollback", tracked_rollback)
    monkeypatch.setattr(db_session, "execute", failing_execute)

    with pytest.raises(RuntimeError, match="Simulated database failure"):
        NotificationRepository.claim_next(db_session)

    assert len(rollback_calls) == 1




def test_claim_next_returns_none_when_another_worker_claims_first(
    db_session,
    monkeypatch,
):
    from types import SimpleNamespace

    notification = create_notification(db_session)

    original_execute = db_session.execute
    execute_calls = []

    def simulated_execute(*args, **kwargs):
        execute_calls.append(True)
        return SimpleNamespace(rowcount=0)

    monkeypatch.setattr(
        db_session,
        "execute",
        simulated_execute,
    )

    result = NotificationRepository.claim_next(db_session)

    assert result is None
    assert len(execute_calls) == 1

    monkeypatch.setattr(db_session, "execute", original_execute)

    db_session.refresh(notification)

    assert notification.status == "pending"
    assert notification.attempt_count == 0


def test_mark_sent_rolls_back_on_database_error(
    db_session,
    monkeypatch,
):
    notification = create_notification(db_session)

    rollback_calls = []
    original_rollback = db_session.rollback

    def tracked_rollback():
        rollback_calls.append(True)
        original_rollback()

    def failing_commit():
        raise RuntimeError("Simulated commit failure")

    monkeypatch.setattr(db_session, "rollback", tracked_rollback)
    monkeypatch.setattr(db_session, "commit", failing_commit)

    with pytest.raises(RuntimeError, match="Simulated commit failure"):
        NotificationRepository.mark_sent(db_session, notification)

    assert len(rollback_calls) == 1


def test_recover_stale_claims_rolls_back_on_database_error(
    db_session,
    monkeypatch,
):
    rollback_calls = []
    original_rollback = db_session.rollback

    def tracked_rollback():
        rollback_calls.append(True)
        original_rollback()

    def failing_execute(*args, **kwargs):
        raise RuntimeError("Simulated recovery database failure")

    monkeypatch.setattr(db_session, "rollback", tracked_rollback)
    monkeypatch.setattr(db_session, "execute", failing_execute)

    with pytest.raises(
        RuntimeError,
        match="Simulated recovery database failure",
    ):
        NotificationRepository.recover_stale_claims(db_session)

    assert len(rollback_calls) == 1


def test_mark_failed_rolls_back_on_database_error(
    db_session,
    monkeypatch,
):
    notification = create_notification(db_session)

    rollback_calls = []
    original_rollback = db_session.rollback

    def tracked_rollback():
        rollback_calls.append(True)
        original_rollback()

    def failing_commit():
        raise RuntimeError("Simulated failure update error")

    monkeypatch.setattr(db_session, "rollback", tracked_rollback)
    monkeypatch.setattr(db_session, "commit", failing_commit)

    with pytest.raises(
        RuntimeError,
        match="Simulated failure update error",
    ):
        NotificationRepository.mark_failed(
            db_session,
            notification,
            "Temporary delivery failure",
        )

    assert len(rollback_calls) == 1




def test_notification_idempotency_returns_existing_record(db_session):
    notification_data = {
        "vehicle_id": 1,
        "owner_id": 1,
        "fault_event_id": 1,
        "recipient_type": "owner",
        "recipient_email": "pytest.owner@example.com",
        "notification_type": "service_alert",
        "subject": "AutoGuard service alert",
        "message": "Please review your vehicle service proposal.",
        "status": "pending",
        "idempotency_key": "appointment:100:owner:proposal:v1",
    }

    first = NotificationRepository.create(
        db_session,
        notification_data,
    )

    second = NotificationRepository.create(
        db_session,
        notification_data,
    )

    assert first.id == second.id
    assert (
        db_session.query(Notification)
        .filter_by(
            idempotency_key="appointment:100:owner:proposal:v1"
        )
        .count()
        == 1
    )


def test_notification_create_without_commit(db_session):
    notification_data = {
        "vehicle_id": 1,
        "owner_id": 1,
        "fault_event_id": 1,
        "recipient_type": "owner",
        "recipient_email": "pytest.owner@example.com",
        "notification_type": "service_alert",
        "subject": "AutoGuard service alert",
        "message": "Please review your vehicle service proposal.",
        "status": "pending",
        "idempotency_key": "appointment:101:owner:proposal:v1",
    }

    notification = NotificationRepository.create(
        db_session,
        notification_data,
        commit=False,
    )

    assert notification.id is not None
    assert db_session.in_transaction()

    db_session.rollback()

    assert NotificationRepository.get_by_id(
        db_session,
        notification.id,
    ) is None


def test_different_idempotency_keys_create_separate_notifications(
    db_session,
):
    base_data = {
        "vehicle_id": 1,
        "owner_id": 1,
        "fault_event_id": 1,
        "recipient_type": "owner",
        "recipient_email": "pytest.owner@example.com",
        "notification_type": "service_alert",
        "subject": "AutoGuard service alert",
        "message": "Please review your vehicle service proposal.",
        "status": "pending",
    }

    first = NotificationRepository.create(
        db_session,
        {
            **base_data,
            "idempotency_key": "appointment:102:owner:proposal:v1",
        },
    )

    second = NotificationRepository.create(
        db_session,
        {
            **base_data,
            "idempotency_key": "appointment:103:owner:proposal:v1",
        },
    )

    assert first.id != second.id


def test_database_failure_after_email_delivery_does_not_retry_as_email_error(
    db_session,
    monkeypatch,
):
    notification = create_notification(db_session)
    email_calls = []

    def mock_send_email(**kwargs):
        email_calls.append(kwargs)

    def failing_mark_sent(db, notification):
        raise RuntimeError("Simulated database persistence failure")

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        mock_send_email,
    )
    monkeypatch.setattr(
        "app.services.notification_delivery_service.NotificationRepository.mark_sent",
        failing_mark_sent,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated database persistence failure",
    ):
        NotificationDeliveryService.process_next(db_session)

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    # Email was transmitted exactly once.
    assert len(email_calls) == 1

    # The database error was propagated, not treated as an email failure.
    assert updated.status == "sending"
    assert updated.attempt_count == 1
    assert updated.error_message is None


def test_unexpected_email_exception_does_not_mark_notification_sent(
    db_session,
    monkeypatch,
):
    notification = create_notification(db_session)

    def mock_send_email(**kwargs):
        raise RuntimeError("Unexpected email transport error")

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        mock_send_email,
    )

    with pytest.raises(
        RuntimeError,
        match="Unexpected email transport error",
    ):
        NotificationDeliveryService.process_next(db_session)

    updated = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    # Unexpected transport errors must never produce a false success.
    assert updated.status == "sending"
    assert updated.attempt_count == 1
    assert updated.sent_at is None


def test_retry_failed_requeues_one_additional_attempt(db_session):
    notification = create_notification(db_session)
    notification.status = "failed"
    notification.attempt_count = 3
    notification.max_attempts = 3
    notification.error_message = "Previous provider timeout"
    db_session.commit()

    retried = NotificationRepository.retry_failed(
        db_session,
        notification.id,
    )

    assert retried is not None
    assert retried.status == "pending"
    assert retried.attempt_count == 3
    assert retried.max_attempts == 4
    assert retried.next_retry_at is not None
    assert "Manually requeued" in retried.error_message
