from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from app.models.appointment import Appointment
from app.models.audit_log import AuditLog
from app.schemas.appointment import AppointmentCreate, AppointmentDecision
from app.services.appointment_action_token_service import (
    AppointmentActionTokenService,
)
from app.services.appointment_service import AppointmentService
from app.services.inbound_email_service import InboundEmailService


def create_appointment(
    db_session, vehicle, fault, vehicle_ownership, service_centre
):
    data = AppointmentCreate(
        vehicle_id=vehicle.id,
        service_centre_id=service_centre.id,
        fault_event_id=fault.id,
        proposed_datetime=datetime.now(timezone.utc) + timedelta(days=2),
        service_notes="Inspect and diagnose the reported fault.",
    )
    return AppointmentService.create_appointment(db_session, data)


def accept_as_owner(db_session, appointment):
    return AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        AppointmentDecision(owner_response="accepted"),
    )


def make_message(body):
    message = EmailMessage()
    message.set_content(body)
    return message


def test_extract_accept_reply():
    result = InboundEmailService._extract_reply(
        make_message("ACCEPT abcdefghijklmnopqrstuvwxyz123456")
    )
    assert result == ("ACCEPT", "abcdefghijklmnopqrstuvwxyz123456")


def test_extract_reject_reply():
    result = InboundEmailService._extract_reply(
        make_message("REJECT abcdefghijklmnopqrstuvwxyz123456")
    )
    assert result == ("REJECT", "abcdefghijklmnopqrstuvwxyz123456")


def test_extract_reply_rejects_free_text():
    result = InboundEmailService._extract_reply(
        make_message("Yes, I accept the appointment.")
    )
    assert result is None


def test_extract_reply_ignores_quoted_command():
    result = InboundEmailService._extract_reply(
        make_message(
            "Thanks for the email.\n"
            "> ACCEPT abcdefghijklmnopqrstuvwxyz123456"
        )
    )
    assert result is None


def test_decode_sender_normalizes_email():
    assert (
        InboundEmailService._decode_sender(
            "Pytest Owner <PYTEST.OWNER@example.com>"
        )
        == "pytest.owner@example.com"
    )


def test_valid_owner_email_reply_accepts_appointment(
    db_session, owner, vehicle, fault, vehicle_ownership, service_centre
):
    appointment = create_appointment(
        db_session, vehicle, fault, vehicle_ownership, service_centre
    )
    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
        AppointmentActionTokenService.ACTION_OWNER_EMAIL_REPLY,
    )

    result = InboundEmailService._apply_reply(
        db_session, owner.email, "ACCEPT", token
    )

    assert result is True
    db_session.refresh(appointment)
    assert appointment.owner_response == "accepted"

    audit = db_session.query(AuditLog).filter(
        AuditLog.entity_id == str(appointment.id),
        AuditLog.action == "owner_email_accept",
    ).first()
    assert audit is not None
    assert audit.actor_type == "owner"


def test_owner_email_reply_rejects_wrong_sender(
    db_session, owner, vehicle, fault, vehicle_ownership, service_centre
):
    appointment = create_appointment(
        db_session, vehicle, fault, vehicle_ownership, service_centre
    )
    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
        AppointmentActionTokenService.ACTION_OWNER_EMAIL_REPLY,
    )

    result = InboundEmailService._apply_reply(
        db_session, "attacker@example.com", "ACCEPT", token
    )

    assert result is False
    db_session.refresh(appointment)
    assert appointment.owner_response == "pending"


def test_invalid_email_token_is_rejected(
    db_session, owner, vehicle, fault, vehicle_ownership, service_centre
):
    appointment = create_appointment(
        db_session, vehicle, fault, vehicle_ownership, service_centre
    )

    result = InboundEmailService._apply_reply(
        db_session,
        owner.email,
        "ACCEPT",
        "invalid-token-value-that-is-long-enough",
    )

    assert result is False
    db_session.refresh(appointment)
    assert appointment.owner_response == "pending"


def test_valid_service_centre_email_reply_accepts_appointment(
    db_session, owner, vehicle, fault, vehicle_ownership, service_centre
):
    appointment = create_appointment(
        db_session, vehicle, fault, vehicle_ownership, service_centre
    )
    accept_as_owner(db_session, appointment)

    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
        AppointmentActionTokenService.ACTION_SERVICE_CENTRE_EMAIL_REPLY,
    )

    result = InboundEmailService._apply_reply(
        db_session, service_centre.email, "ACCEPT", token
    )

    assert result is True
    db_session.refresh(appointment)
    assert appointment.service_centre_response == "accepted"
    assert appointment.status == "confirmed"

    audit = db_session.query(AuditLog).filter(
        AuditLog.entity_id == str(appointment.id),
        AuditLog.action == "service_centre_email_accept",
    ).first()
    assert audit is not None
    assert audit.actor_type == "service_centre"


def test_service_centre_email_reply_rejects_wrong_sender(
    db_session, owner, vehicle, fault, vehicle_ownership, service_centre
):
    appointment = create_appointment(
        db_session, vehicle, fault, vehicle_ownership, service_centre
    )
    accept_as_owner(db_session, appointment)

    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
        AppointmentActionTokenService.ACTION_SERVICE_CENTRE_EMAIL_REPLY,
    )

    result = InboundEmailService._apply_reply(
        db_session, "attacker@example.com", "ACCEPT", token
    )

    assert result is False
    db_session.refresh(appointment)
    assert appointment.service_centre_response == "pending"


def test_used_owner_email_token_cannot_be_reused(
    db_session, owner, vehicle, fault, vehicle_ownership, service_centre
):
    appointment = create_appointment(
        db_session, vehicle, fault, vehicle_ownership, service_centre
    )
    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
        AppointmentActionTokenService.ACTION_OWNER_EMAIL_REPLY,
    )

    first = InboundEmailService._apply_reply(
        db_session, owner.email, "ACCEPT", token
    )
    second = InboundEmailService._apply_reply(
        db_session, owner.email, "ACCEPT", token
    )

    assert first is True
    assert second is False
