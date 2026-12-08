
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_database
from app.main import app
from app.models.appointment_action_token import AppointmentActionToken
from app.models.audit_log import AuditLog
from app.models.appointment import Appointment
from app.schemas.appointment import AppointmentCreate, AppointmentDecision
from app.services.appointment_action_token_service import (
    AppointmentActionTokenService,
)
from app.services.appointment_service import AppointmentService


@pytest.fixture
def client(db_session):
    def override_get_database():
        yield db_session

    app.dependency_overrides[get_database] = override_get_database

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def create_owner_accepted_appointment(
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
        service_notes="Inspect the vehicle and diagnose the reported fault.",
    )

    appointment = AppointmentService.create_appointment(
        db_session,
        appointment_data,
    )

    decision = AppointmentDecision(
        owner_response="accepted",
        owner_message="I accept the proposed appointment.",
    )

    appointment = AppointmentService.decide_appointment(
        db_session,
        appointment.id,
        decision,
    )

    return appointment


def test_get_acceptance_page_does_not_accept_appointment(
    client,
    db_session,
    vehicle,
    fault,
    vehicle_ownership,
    service_centre,
):
    appointment = create_owner_accepted_appointment(
        db_session,
        vehicle,
        fault,
        vehicle_ownership,
        service_centre,
    )

    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
    )

    response = client.get(
        f"/api/v1/appointments/actions/service-centre/{token}"
    )

    assert response.status_code == 200
    assert "Accept Appointment" in response.text

    db_session.refresh(appointment)

    assert appointment.status == "owner_accepted"
    assert appointment.service_centre_response == "pending"


def test_service_centre_acceptance_records_appointment_and_audit(
    client,
    db_session,
    vehicle,
    fault,
    vehicle_ownership,
    service_centre,
):
    appointment = create_owner_accepted_appointment(
        db_session,
        vehicle,
        fault,
        vehicle_ownership,
        service_centre,
    )

    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
    )

    response = client.post(
        f"/api/v1/appointments/actions/service-centre/{token}/accept"
    )

    assert response.status_code == 200
    assert "Appointment Accepted Successfully" in response.text

    db_session.refresh(appointment)

    assert appointment.status == "confirmed"
    assert appointment.service_centre_response == "accepted"
    assert appointment.confirmed_datetime is not None

    audit = (
        db_session.query(AuditLog)
        .filter(
            AuditLog.action == "appointment.accepted",
            AuditLog.entity_id == str(appointment.id),
        )
        .first()
    )

    assert audit is not None
    assert audit.actor_type == "service_centre"
    assert audit.actor_id == str(service_centre.id)

    token_record = (
        db_session.query(AppointmentActionToken)
        .filter(
            AppointmentActionToken.appointment_id == appointment.id
        )
        .first()
    )

    assert token_record is not None
    assert token_record.used_at is not None

    assert (
        AppointmentActionTokenService.get_valid_token(
            db_session,
            token,
        )
        is None
    )


def test_used_acceptance_token_cannot_be_reused(
    client,
    db_session,
    vehicle,
    fault,
    vehicle_ownership,
    service_centre,
):
    appointment = create_owner_accepted_appointment(
        db_session,
        vehicle,
        fault,
        vehicle_ownership,
        service_centre,
    )

    token = AppointmentActionTokenService.issue_token(
        db_session,
        appointment.id,
    )

    first_response = client.post(
        f"/api/v1/appointments/actions/service-centre/{token}/accept"
    )

    second_response = client.post(
        f"/api/v1/appointments/actions/service-centre/{token}/accept"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 410


def test_invalid_acceptance_token_is_rejected(client):
    response = client.post(
        "/api/v1/appointments/actions/service-centre/invalid-token/accept"
    )

    assert response.status_code == 410
