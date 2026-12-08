from datetime import datetime, timedelta, timezone

import pytest

from app.models.appointment import Appointment
from app.repositories.repair_record_repository import RepairRecordRepository
from app.schemas.repair_record import RepairRecordCreate
from app.services.repair_record_service import RepairRecordService


def create_confirmed_appointment(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
    status="confirmed",
):
    appointment_datetime = datetime.now(timezone.utc) + timedelta(days=7)

    appointment = Appointment(
        vehicle_id=vehicle.id,
        owner_id=owner.id,
        service_centre_id=service_centre.id,
        fault_event_id=fault.id,
        proposed_datetime=appointment_datetime,
        confirmed_datetime=appointment_datetime if status == "confirmed" else None,
        status=status,
        owner_response="accepted" if status == "confirmed" else "pending",
        service_centre_response="accepted" if status == "confirmed" else "pending",
    )

    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    return appointment


def create_repair_data(appointment, **overrides):
    data = {
        "appointment_id": appointment.id,
        "vehicle_id": appointment.vehicle_id,
        "fault_event_id": appointment.fault_event_id,
        "technician_name": "Test Technician",
        "technician_observations": "Engine temperature exceeded normal range.",
        "repair_action": "Inspected and repaired the cooling system.",
        "components_replaced": "Coolant hose",
        "repair_status": "pending",
        "repair_outcome": None,
    }

    data.update(overrides)

    return RepairRecordCreate(**data)


def test_create_repair_record_for_confirmed_appointment(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    appointment = create_confirmed_appointment(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    repair_data = create_repair_data(appointment)

    repair_record = RepairRecordService.create_repair_record(
        db_session,
        repair_data,
    )

    assert repair_record.id is not None
    assert repair_record.appointment_id == appointment.id
    assert repair_record.vehicle_id == vehicle.id
    assert repair_record.fault_event_id == fault.id
    assert repair_record.technician_name == "Test Technician"
    assert repair_record.repair_status == "pending"
    assert repair_record.started_at is None
    assert repair_record.completed_at is None


def test_reject_repair_record_for_unconfirmed_appointment(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    appointment = create_confirmed_appointment(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
        status="proposed",
    )

    repair_data = create_repair_data(appointment)

    with pytest.raises(ValueError, match="confirmed appointment"):
        RepairRecordService.create_repair_record(
            db_session,
            repair_data,
        )


def test_reject_vehicle_mismatch(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    appointment = create_confirmed_appointment(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    repair_data = create_repair_data(
        appointment,
        vehicle_id=vehicle.id + 100,
    )

    with pytest.raises(ValueError, match="does not belong"):
        RepairRecordService.create_repair_record(
            db_session,
            repair_data,
        )


def test_reject_fault_mismatch(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    appointment = create_confirmed_appointment(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    repair_data = create_repair_data(
        appointment,
        fault_event_id=fault.id + 100,
    )

    with pytest.raises(ValueError, match="does not reference"):
        RepairRecordService.create_repair_record(
            db_session,
            repair_data,
        )


def test_prevent_duplicate_repair_record_for_appointment(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    appointment = create_confirmed_appointment(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    repair_data = create_repair_data(appointment)

    RepairRecordService.create_repair_record(
        db_session,
        repair_data,
    )

    with pytest.raises(ValueError, match="already exists"):
        RepairRecordService.create_repair_record(
            db_session,
            repair_data,
        )


def test_retrieve_repair_record_by_id_and_appointment(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    appointment = create_confirmed_appointment(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    repair_record = RepairRecordService.create_repair_record(
        db_session,
        create_repair_data(appointment),
    )

    retrieved_by_id = RepairRecordService.get_repair_record(
        db_session,
        repair_record.id,
    )

    retrieved_by_appointment = (
        RepairRecordService.get_repair_record_by_appointment(
            db_session,
            appointment.id,
        )
    )

    assert retrieved_by_id.id == repair_record.id
    assert retrieved_by_appointment.id == repair_record.id


def test_retrieve_repair_records_by_vehicle(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    appointment = create_confirmed_appointment(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    repair_record = RepairRecordService.create_repair_record(
        db_session,
        create_repair_data(appointment),
    )

    records = RepairRecordService.get_repair_records_by_vehicle(
        db_session,
        vehicle.id,
    )

    assert len(records) == 1
    assert records[0].id == repair_record.id


def test_reject_retrieval_of_nonexistent_repair_record(db_session):
    with pytest.raises(LookupError, match="Repair record not found"):
        RepairRecordService.get_repair_record(
            db_session,
            99999,
        )
