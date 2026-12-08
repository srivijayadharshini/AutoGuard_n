import pytest
from datetime import datetime, timedelta, timezone
from app.models.appointment import Appointment
from app.schemas.repair_feedback import RepairFeedbackCreate
from app.schemas.repair_record import RepairRecordCreate
from app.schemas.rca_record import RCARecordCreate
from app.schemas.capa_action import CAPAActionCreate
from app.services.repair_feedback_service import RepairFeedbackService
from app.services.repair_record_service import RepairRecordService
from app.services.rca_record_service import RCARecordService
from app.services.capa_action_service import CAPAActionService


def create_rca(db_session, owner, vehicle, service_centre, fault):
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
        repair_status="completed",
        repair_outcome="Cooling system restored.",
    )

    repair_record = RepairRecordService.create_repair_record(
        db_session,
        repair_data,
    )

    feedback_data = RepairFeedbackCreate(
        repair_record_id=repair_record.id,
        actual_fault_cause="Coolant hose leakage caused overheating.",
        technician_feedback="Replaced the hose and tested the cooling system.",
        repair_effectiveness="effective",
        issue_resolved=True,
        recurrence_observed=False,
        additional_observations="No leakage during post-repair inspection.",
    )

    RepairFeedbackService.submit_feedback(db_session, feedback_data)

    rca_data = RCARecordCreate(
        repair_record_id=repair_record.id,
        fault_category="Cooling System",
        identified_root_cause="Coolant hose material degradation caused leakage.",
        contributing_factors="Prolonged heat exposure.",
        analysis_method="Technician inspection",
        confidence_level="high",
        manufacturing_related=True,
    )

    return RCARecordService.create_rca_record(db_session, rca_data)


def create_capa_data(rca_record, **overrides):
    data = {
        "rca_record_id": rca_record.id,
        "action_type": "corrective",
        "action_description": "Inspect and replace degraded coolant hoses.",
        "responsible_department": "Quality Control",
        "responsible_person": "Test Manager",
        "priority": "high",
        "due_date": datetime.now(timezone.utc) + timedelta(days=30),
    }

    data.update(overrides)

    return CAPAActionCreate(**data)


def test_create_corrective_capa_action(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)

    capa = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(rca),
    )

    assert capa.id is not None
    assert capa.rca_record_id == rca.id
    assert capa.action_type == "corrective"
    assert capa.priority == "high"
    assert capa.status == "proposed"
    assert capa.responsible_department == "Quality Control"


def test_create_preventive_capa_action_for_same_rca(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)

    corrective = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(rca),
    )

    preventive = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(
            rca,
            action_type="preventive",
            action_description="Introduce periodic coolant hose inspections.",
            priority="medium",
        ),
    )

    assert corrective.id != preventive.id
    assert corrective.rca_record_id == preventive.rca_record_id
    assert preventive.action_type == "preventive"


def test_reject_capa_action_for_nonexistent_rca(db_session):
    capa_data = CAPAActionCreate(
        rca_record_id=99999,
        action_type="corrective",
        action_description="Investigate the reported component failure.",
    )

    with pytest.raises(LookupError, match="RCA record not found"):
        CAPAActionService.create_capa_action(db_session, capa_data)


def test_retrieve_capa_action_by_id_and_rca(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)

    capa = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(rca),
    )

    retrieved = CAPAActionService.get_capa_action(db_session, capa.id)
    actions = CAPAActionService.get_capa_actions_by_rca(db_session, rca.id)

    assert retrieved.id == capa.id
    assert len(actions) == 1
    assert actions[0].id == capa.id


def test_reject_retrieval_of_nonexistent_capa_action(db_session):
    with pytest.raises(LookupError, match="CAPA action not found"):
        CAPAActionService.get_capa_action(db_session, 99999)


def test_reject_capa_lookup_for_nonexistent_rca(db_session):
    with pytest.raises(LookupError, match="RCA record not found"):
        CAPAActionService.get_capa_actions_by_rca(db_session, 99999)


def test_list_multiple_capa_actions_for_same_rca(
    db_session,
    owner,
    vehicle,
    service_centre,
    fault,
):
    rca = create_rca(db_session, owner, vehicle, service_centre, fault)

    first = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(rca),
    )

    second = CAPAActionService.create_capa_action(
        db_session,
        create_capa_data(
            rca,
            action_type="preventive",
            action_description="Add coolant hose durability checks to production.",
        ),
    )

    actions = CAPAActionService.get_capa_actions_by_rca(db_session, rca.id)

    assert len(actions) == 2
    assert {action.id for action in actions} == {first.id, second.id}
