
from datetime import datetime, timezone

from app.models.agent_execution_log import AgentExecutionLog
from app.models.fault_event import FaultEvent
from app.models.workflow_execution import WorkflowExecution
from app.schemas.telemetry import TelemetryCreate
from app.services.telemetry_service import TelemetryService


def submit_telemetry(db, vehicle_id, **readings):
    data = {
        "vehicle_id": vehicle_id,
        "source": "TELEMATICS",
        "recorded_at": datetime.now(timezone.utc),
        **readings,
    }

    return TelemetryService.record_telemetry(
        db,
        TelemetryCreate(**data)
    )


def test_new_fault_triggers_autonomous_workflow(db_session):
    vehicle_id = db_session.query(FaultEvent).first().vehicle_id

    telemetry = submit_telemetry(
        db_session,
        vehicle_id,
        engine_temperature=118.0
    )

    fault = (
        db_session.query(FaultEvent)
        .filter_by(
            vehicle_id=vehicle_id,
            fault_code="ENG_TEMP_HIGH"
        )
        .one()
    )

    workflow = (
        db_session.query(WorkflowExecution)
        .filter_by(vehicle_id=vehicle_id)
        .one()
    )

    assert telemetry.id is not None
    assert fault.status == "detected"
    assert fault.telemetry_record_id == telemetry.id

    assert workflow.status == "awaiting_owner_action"
    assert workflow.trigger_event == "new_fault_detected"

    assert len(telemetry.orchestration_results) == 1

    logs = (
        db_session.query(AgentExecutionLog)
        .filter_by(workflow_execution_id=workflow.id)
        .all()
    )

    assert len(logs) == 2
    assert all(log.status == "completed" for log in logs)


def test_repeated_fault_updates_without_new_workflow(db_session):
    vehicle_id = db_session.query(FaultEvent).first().vehicle_id

    first_telemetry = submit_telemetry(
        db_session,
        vehicle_id,
        engine_temperature=118.0
    )

    second_telemetry = submit_telemetry(
        db_session,
        vehicle_id,
        engine_temperature=120.0
    )

    fault = (
        db_session.query(FaultEvent)
        .filter_by(
            vehicle_id=vehicle_id,
            fault_code="ENG_TEMP_HIGH"
        )
        .one()
    )

    assert fault.occurrence_count == 2
    assert fault.telemetry_record_id == second_telemetry.id

    assert len(first_telemetry.orchestration_results) == 1
    assert second_telemetry.orchestration_results == []

    assert db_session.query(WorkflowExecution).count() == 1
    assert db_session.query(AgentExecutionLog).count() == 2


def test_recovered_fault_does_not_start_new_workflow(db_session):
    vehicle_id = db_session.query(FaultEvent).first().vehicle_id

    submit_telemetry(
        db_session,
        vehicle_id,
        engine_temperature=118.0
    )

    recovery_telemetry = submit_telemetry(
        db_session,
        vehicle_id,
        engine_temperature=100.0
    )

    fault = (
        db_session.query(FaultEvent)
        .filter_by(
            vehicle_id=vehicle_id,
            fault_code="ENG_TEMP_HIGH"
        )
        .one()
    )

    assert fault.status == "resolved"
    assert recovery_telemetry.orchestration_results == []

    assert db_session.query(WorkflowExecution).count() == 1
    assert db_session.query(AgentExecutionLog).count() == 2


def test_normal_telemetry_does_not_start_workflow(db_session):
    vehicle_id = db_session.query(FaultEvent).first().vehicle_id

    telemetry = submit_telemetry(
        db_session,
        vehicle_id,
        engine_temperature=90.0,
        vibration_level=2.0,
        battery_voltage=12.5,
        engine_rpm=2500.0
    )

    assert telemetry.id is not None
    assert telemetry.orchestration_results == []

    assert db_session.query(WorkflowExecution).count() == 0
    assert db_session.query(AgentExecutionLog).count() == 0
