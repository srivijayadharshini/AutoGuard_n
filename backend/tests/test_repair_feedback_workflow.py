from datetime import datetime, timedelta, timezone

import pytest

from app.models.appointment import Appointment
from app.schemas.repair_feedback import RepairFeedbackCreate
from app.schemas.repair_record import RepairRecordCreate
from app.services.repair_feedback_service import RepairFeedbackService
from app.services.repair_record_service import RepairRecordService


def create_completed_repair(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
    repair_status="completed",
):
    appointment_datetime = datetime.now(timezone.utc) + timedelta(days=7)

    appointment = Appointment(
        vehicle_id=vehicle.id,
        owner_id=owner.id,
        service_centre_id=service_centre.id,
        fault_event_id=fault.id,
        proposed_datetime=appointment_datetime,
        confirmed_datetime=appointment_datetime,
        status="confirmed",
        owner_response="accepted",
        service_centre_response="accepted",
    )

    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)

    repair_data = RepairRecordCreate(
        appointment_id=appointment.id,
        vehicle_id=vehicle.id,
        fault_event_id=fault.id,
        technician_name="Test Technician",
        technician_observations="Engine overheating was observed.",
        repair_action="Cooling system inspected and repaired.",
        components_replaced="Coolant hose",
        repair_status=repair_status,
        repair_outcome="Cooling system restored.",
    )

    return RepairRecordService.create_repair_record(
        db_session,
        repair_data,
    )


def create_feedback_data(repair_record, **overrides):
    data = {
        "repair_record_id": repair_record.id,
        "actual_fault_cause": "Coolant hose leakage caused overheating.",
        "technician_feedback": "Replaced the hose and tested the cooling system.",
        "repair_effectiveness": "effective",
        "issue_resolved": True,
        "recurrence_observed": False,
        "additional_observations": "No leakage during post-repair inspection.",
    }

    data.update(overrides)

    return RepairFeedbackCreate(**data)


def test_submit_feedback_for_completed_repair(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_completed_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    feedback = RepairFeedbackService.submit_feedback(
        db_session,
        create_feedback_data(repair_record),
    )

    assert feedback.id is not None
    assert feedback.repair_record_id == repair_record.id
    assert feedback.actual_fault_cause.startswith("Coolant hose")
    assert feedback.repair_effectiveness == "effective"
    assert feedback.issue_resolved is True
    assert feedback.recurrence_observed is False


def test_reject_feedback_for_incomplete_repair(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_completed_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
        repair_status="in_progress",
    )

    with pytest.raises(ValueError, match="completed repair"):
        RepairFeedbackService.submit_feedback(
            db_session,
            create_feedback_data(repair_record),
        )


def test_reject_feedback_for_nonexistent_repair(db_session):
    feedback_data = RepairFeedbackCreate(
        repair_record_id=99999,
        actual_fault_cause="Unknown cause for this test.",
        technician_feedback="Test feedback for missing repair.",
        repair_effectiveness="ineffective",
        issue_resolved=False,
    )

    with pytest.raises(LookupError, match="Repair record not found"):
        RepairFeedbackService.submit_feedback(
            db_session,
            feedback_data,
        )


def test_prevent_duplicate_feedback(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_completed_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    feedback_data = create_feedback_data(repair_record)

    RepairFeedbackService.submit_feedback(
        db_session,
        feedback_data,
    )

    with pytest.raises(ValueError, match="already been submitted"):
        RepairFeedbackService.submit_feedback(
            db_session,
            feedback_data,
        )


def test_retrieve_feedback_by_id_and_repair_record(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_completed_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    feedback = RepairFeedbackService.submit_feedback(
        db_session,
        create_feedback_data(repair_record),
    )

    retrieved_by_id = RepairFeedbackService.get_feedback(
        db_session,
        feedback.id,
    )

    retrieved_by_repair = (
        RepairFeedbackService.get_feedback_by_repair_record(
            db_session,
            repair_record.id,
        )
    )

    assert retrieved_by_id.id == feedback.id
    assert retrieved_by_repair.id == feedback.id


def test_reject_retrieval_of_nonexistent_feedback(db_session):
    with pytest.raises(LookupError, match="Repair feedback not found"):
        RepairFeedbackService.get_feedback(
            db_session,
            99999,
        )


def test_reject_feedback_lookup_for_nonexistent_repair(db_session):
    with pytest.raises(LookupError, match="Repair record not found"):
        RepairFeedbackService.get_feedback_by_repair_record(
            db_session,
            99999,
        )
