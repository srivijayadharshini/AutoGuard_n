
from datetime import datetime, timedelta, timezone

import pytest

from app.models.notification import Notification
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentDecision,
    ServiceCentreDecision
)
from app.services.appointment_service import AppointmentService


def future_datetime(days=7):
    return datetime.now(timezone.utc) + timedelta(days=days)


def assert_same_datetime(actual, expected):
    assert actual.replace(tzinfo=timezone.utc) == expected.astimezone(
        timezone.utc
    )

def create_appointment(
    db_session,
    vehicle,
    service_centre,
    fault
):
    data = AppointmentCreate(
        vehicle_id=vehicle.id,
        service_centre_id=service_centre.id,
        fault_event_id=fault.id,
        proposed_datetime=future_datetime(),
        service_notes="Inspect reported engine fault."
    )

    return AppointmentService.create_appointment(
        db_session,
        data
    )


def get_notifications(db_session, appointment_id):
    return (
        db_session.query(Notification)
        .filter(
            Notification.appointment_id == appointment_id
        )
        .order_by(Notification.id)
        .all()
    )


def test_appointment_creation_creates_owner_notification(
    db_session,
    owner,
    vehicle,
    vehicle_ownership,
    service_centre,
    fault
):
    appointment = create_appointment(
        db_session,
        vehicle,
        service_centre,
        fault
    )

    notifications = get_notifications(
        db_session,
        appointment.id
    )

    assert appointment.owner_id == owner.id
    assert appointment.status == "proposed"

    assert len(notifications) == 1

    assert notifications[0].recipient_type == "owner"
    assert notifications[0].recipient_email == owner.email
    assert notifications[0].status == "pending"

    assert notifications[0].idempotency_key == (
        f"appointment:{appointment.id}:owner:service_proposal:v1"
    )


def test_owner_acceptance_creates_service_centre_notification(
    db_session,
    vehicle,
    vehicle_ownership,
    service_centre,
    fault
):
    appointment = create_appointment(
        db_session,
        vehicle,
        service_centre,
        fault
    )

    decision = AppointmentDecision(
        owner_response="accepted"
    )

    updated = AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        decision
    )

    notifications = get_notifications(
        db_session,
        appointment.id
    )

    assert updated.status == "owner_accepted"
    assert updated.owner_response == "accepted"

    assert len(notifications) == 2

    service_notification = next(
        item for item in notifications
        if item.recipient_type == "service_centre"
    )

    assert service_notification.recipient_email == service_centre.email
    assert service_notification.status == "pending"


def test_owner_rejection_does_not_notify_service_centre(
    db_session,
    vehicle,
    vehicle_ownership,
    service_centre,
    fault
):
    appointment = create_appointment(
        db_session,
        vehicle,
        service_centre,
        fault
    )

    decision = AppointmentDecision(
        owner_response="rejected"
    )

    updated = AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        decision
    )

    notifications = get_notifications(
        db_session,
        appointment.id
    )

    assert updated.status == "rejected"
    assert updated.owner_response == "rejected"

    assert len(notifications) == 1
    assert notifications[0].recipient_type == "owner"


def test_owner_rescheduling_does_not_notify_service_centre(
    db_session,
    vehicle,
    vehicle_ownership,
    service_centre,
    fault
):
    appointment = create_appointment(
        db_session,
        vehicle,
        service_centre,
        fault
    )

    alternative_datetime = future_datetime(days=10)

    decision = AppointmentDecision(
        owner_response="reschedule_requested",
        selected_datetime=alternative_datetime
    )

    updated = AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        decision
    )

    notifications = get_notifications(
        db_session,
        appointment.id
    )

    assert updated.status == "reschedule_requested"
    assert_same_datetime(
    updated.proposed_datetime,
    alternative_datetime
)

    assert len(notifications) == 1
    assert notifications[0].recipient_type == "owner"


def test_service_centre_rescheduling_requires_owner_reconfirmation(
    db_session,
    vehicle,
    vehicle_ownership,
    service_centre,
    fault
):
    appointment = create_appointment(
        db_session,
        vehicle,
        service_centre,
        fault
    )

    AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        AppointmentDecision(
            owner_response="accepted"
        )
    )

    alternative_datetime = future_datetime(days=12)

    updated = AppointmentService.decide_by_service_centre(
        db_session,
        appointment.id,
        ServiceCentreDecision(
            service_centre_response="reschedule_requested",
            selected_datetime=alternative_datetime,
            service_centre_message="Technician availability requires a new date."
        )
    )

    assert updated.status == "awaiting_owner_reconfirmation"
    assert updated.confirmed_datetime is None
    assert_same_datetime(
    updated.service_centre_proposed_datetime,
    alternative_datetime
)

    with pytest.raises(ValueError):
        AppointmentService.decide_by_service_centre(
            db_session,
            appointment.id,
            ServiceCentreDecision(
                service_centre_response="accepted"
            )
        )


def test_owner_can_accept_service_centre_alternative(
    db_session,
    vehicle,
    vehicle_ownership,
    service_centre,
    fault
):
    appointment = create_appointment(
        db_session,
        vehicle,
        service_centre,
        fault
    )

    AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        AppointmentDecision(
            owner_response="accepted"
        )
    )

    alternative_datetime = future_datetime(days=14)

    AppointmentService.decide_by_service_centre(
        db_session,
        appointment.id,
        ServiceCentreDecision(
            service_centre_response="reschedule_requested",
            selected_datetime=alternative_datetime,
            service_centre_message="Alternative date proposed."
        )
    )

    updated = AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        AppointmentDecision(
            owner_response="accepted"
        )
    )

    assert updated.status == "owner_accepted_rescheduled"
    assert updated.owner_response == "accepted"
    assert_same_datetime(
    updated.proposed_datetime,
    alternative_datetime
)
    assert updated.service_centre_proposed_datetime is None
    assert updated.confirmed_datetime is None
