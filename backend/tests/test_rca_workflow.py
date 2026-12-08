from datetime import datetime, timedelta, timezone

import pytest

from app.models.appointment import Appointment
from app.schemas.repair_feedback import RepairFeedbackCreate
from app.schemas.repair_record import RepairRecordCreate
from app.schemas.rca_record import RCARecordCreate
from app.services.repair_feedback_service import RepairFeedbackService
from app.services.repair_record_service import RepairRecordService
from app.services.rca_record_service import RCARecordService


def create_repair(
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


def submit_feedback(db_session, repair_record):
    feedback_data = RepairFeedbackCreate(
        repair_record_id=repair_record.id,
        actual_fault_cause="Coolant hose leakage caused overheating.",
        technician_feedback="Replaced the hose and tested the cooling system.",
        repair_effectiveness="effective",
        issue_resolved=True,
        recurrence_observed=False,
        additional_observations="No leakage during post-repair inspection.",
    )

    return RepairFeedbackService.submit_feedback(
        db_session,
        feedback_data,
    )


def create_rca_data(repair_record, **overrides):
    data = {
        "repair_record_id": repair_record.id,
        "fault_category": "Cooling System",
        "identified_root_cause": "Coolant hose material degradation caused leakage.",
        "contributing_factors": "Prolonged heat exposure.",
        "analysis_method": "Technician inspection",
        "confidence_level": "high",
        "manufacturing_related": True,
    }

    data.update(overrides)

    return RCARecordCreate(**data)


def test_create_rca_after_completed_repair_and_feedback(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    submit_feedback(db_session, repair_record)

    rca = RCARecordService.create_rca_record(
        db_session,
        create_rca_data(repair_record),
    )

    assert rca.id is not None
    assert rca.repair_record_id == repair_record.id
    assert rca.fault_category == "Cooling System"
    assert rca.manufacturing_related is True
    assert rca.analysis_status == "pending_review"


def test_reject_rca_for_nonexistent_repair(db_session):
    rca_data = RCARecordCreate(
        repair_record_id=99999,
        fault_category="Cooling System",
        identified_root_cause="Unknown root cause for this test.",
    )

    with pytest.raises(LookupError, match="Repair record not found"):
        RCARecordService.create_rca_record(
            db_session,
            rca_data,
        )


def test_reject_rca_without_technician_feedback(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    with pytest.raises(ValueError, match="Technician feedback is required"):
        RCARecordService.create_rca_record(
            db_session,
            create_rca_data(repair_record),
        )


def test_reject_rca_for_incomplete_repair(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
        repair_status="in_progress",
    )

    with pytest.raises(ValueError, match="completed repair"):
        RCARecordService.create_rca_record(
            db_session,
            create_rca_data(repair_record),
        )


def test_prevent_duplicate_rca_records(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    submit_feedback(db_session, repair_record)

    rca_data = create_rca_data(repair_record)

    RCARecordService.create_rca_record(
        db_session,
        rca_data,
    )

    with pytest.raises(ValueError, match="already exists"):
        RCARecordService.create_rca_record(
            db_session,
            rca_data,
        )


def test_retrieve_rca_by_id_and_repair_record(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    repair_record = create_repair(
        db_session,
        owner,
        vehicle,
        service_centre,
        fault,
    )

    submit_feedback(db_session, repair_record)

    rca = RCARecordService.create_rca_record(
        db_session,
        create_rca_data(repair_record),
    )

    retrieved_by_id = RCARecordService.get_rca_record(
        db_session,
        rca.id,
    )

    retrieved_by_repair = (
        RCARecordService.get_rca_by_repair_record(
            db_session,
            repair_record.id,
        )
    )

    assert retrieved_by_id.id == rca.id
    assert retrieved_by_repair.id == rca.id


def test_reject_retrieval_of_nonexistent_rca(db_session):
    with pytest.raises(LookupError, match="RCA record not found"):
        RCARecordService.get_rca_record(
            db_session,
            99999,
        )


def test_reject_rca_lookup_for_nonexistent_repair(db_session):
    with pytest.raises(LookupError, match="Repair record not found"):
        RCARecordService.get_rca_by_repair_record(
            db_session,
            99999,
        )
