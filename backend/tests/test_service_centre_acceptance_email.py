
import re
from datetime import datetime, timedelta, timezone

from app.models.appointment_action_token import AppointmentActionToken
from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository
from app.schemas.appointment import AppointmentCreate, AppointmentDecision
from app.services.appointment_action_token_service import (
    AppointmentActionTokenService,
)
from app.services.appointment_service import AppointmentService
from app.services.email_service import EmailDeliveryError
from app.services.notification_delivery_service import (
    NotificationDeliveryService,
)


def create_service_centre_notification(
    db_session,
    vehicle,
    fault,
    vehicle_ownership,
    service_centre,
):
    appointment_data = AppointmentCreate(
        vehicle_id=vehicle.id,
        service_centre_id=service_centre.id,
        fault_event_id=fault.id,
        proposed_datetime=(
            datetime.now(timezone.utc) + timedelta(days=2)
        ),
        service_notes="Inspect the cooling system and radiator.",
    )

    appointment = AppointmentService.create_appointment(
        db_session,
        appointment_data,
    )

    AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        AppointmentDecision(
            owner_response="accepted",
            owner_message="I accept the appointment.",
        ),
    )

    notifications = NotificationRepository.get_by_appointment(
        db_session,
        appointment.id,
    )

    owner_notification = next(
        item for item in notifications
        if item.recipient_type == "owner"
    )

    service_notification = next(
        item for item in notifications
        if item.recipient_type == "service_centre"
    )

    # Remove the earlier owner notification from the delivery queue.
    NotificationRepository.mark_sent(
        db_session,
        owner_notification,
    )

    return appointment, service_notification


def test_service_centre_email_contains_acceptance_button(
    db_session,
    monkeypatch,
    vehicle,
    fault,
    vehicle_ownership,
    service_centre,
):
    appointment, notification = create_service_centre_notification(
        db_session,
        vehicle,
        fault,
        vehicle_ownership,
        service_centre,
    )

    email_calls = []

    def mock_send_email(**kwargs):
        email_calls.append(kwargs)

    monkeypatch.setattr(
        "app.services.notification_delivery_service.EmailService.send_email",
        mock_send_email,
    )

    result = NotificationDeliveryService.process_next(db_session)

    assert result["status"] == "sent"
    assert len(email_calls) == 1

    email = email_calls[0]

    assert email["recipient_email"] == service_centre.email
    assert "html_message" in email

    html = email["html_message"]

    assert "Accept Appointment" in html
    assert "appointment" in html.lower()
    assert notification.message in email["message"]

    # Extract the raw token from the generated acceptance URL.
    match = re.search(
        r"/actions/service-centre/([A-Za-z0-9_-]+)",
        html,
    )

    assert match is not None

    raw_token = match.group(1)

    # The database stores only the token hash.
    token_record = (
        db_session.query(AppointmentActionToken)
        .filter(
            AppointmentActionToken.appointment_id == appointment.id
        )
        .first()
    )

    assert token_record is not None
    assert token_record.token_hash == (
        AppointmentActionTokenService._hash_token(raw_token)
    )

    assert (
        AppointmentActionTokenService.get_valid_token(
            db_session,
            raw_token,
        )
        is not None
    )

    updated_notification = NotificationRepository.get_by_id(
        db_session,
        notification.id,
    )

    assert updated_notification.status == "sent"


def test_service_centre_email_failure_schedules_retry(
    db_session,
    monkeypatch,
    vehicle,
    fault,
    vehicle_ownership,
    service_centre,
):
    appointment, notification = create_service_centre_notification(
        db_session,
        vehicle,
        fault,
        vehicle_ownership,
        service_centre,
    )

    def mock_send_email(**kwargs):
        assert kwargs.get("html_message")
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

    assert result["status"] == "pending"
    assert updated.status == "pending"
    assert updated.attempt_count == 1
    assert updated.next_retry_at is not None
    assert updated.error_message == "Simulated SMTP failure"

    # A token was issued before the email delivery attempt.
    token_record = (
        db_session.query(AppointmentActionToken)
        .filter(
            AppointmentActionToken.appointment_id == appointment.id
        )
        .first()
    )

    assert token_record is not None
    assert token_record.used_at is None
