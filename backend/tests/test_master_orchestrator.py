
import pytest

from app.agents.master_orchestrator import MasterOrchestrator
from app.models.agent_execution_log import AgentExecutionLog
from app.models.diagnostic_report import DiagnosticReport
from app.models.fault_event import FaultEvent
from app.models.risk_assessment import RiskAssessment
from app.models.workflow_execution import WorkflowExecution
from app.services.diagnostic_service import DiagnosticService
from app.services.risk_assessment_service import RiskAssessmentService

def get_test_fault(db):
    return db.query(FaultEvent).first()


def test_orchestrator_completes_diagnosis_and_risk_assessment(
    db_session
):
    fault = get_test_fault(db_session)

    result = MasterOrchestrator.process_fault(
        db_session,
        fault.id
    )

    assert result["status"] == "awaiting_owner_action"
    assert result["current_step"] == "awaiting_owner_action"

    assert result["diagnosis"]["status"] == "completed"
    assert result["risk_assessment"]["status"] == "completed"

    workflow = db_session.get(
        WorkflowExecution,
        result["workflow_execution_id"]
    )

    assert workflow is not None
    assert workflow.status == "awaiting_owner_action"

    assert db_session.query(DiagnosticReport).count() == 1
    assert db_session.query(RiskAssessment).count() == 1

    logs = (
        db_session.query(AgentExecutionLog)
        .filter_by(workflow_execution_id=workflow.id)
        .all()
    )

    assert len(logs) == 2
    assert all(log.status == "completed" for log in logs)

    assert {
        log.agent_name for log in logs
    } == {
        "Fault Diagnosis Agent",
        "Risk Assessment Agent"
    }


def test_orchestrator_does_not_repeat_existing_workflow(
    db_session
):
    fault = get_test_fault(db_session)

    first_result = MasterOrchestrator.process_fault(
        db_session,
        fault.id
    )

    second_result = MasterOrchestrator.process_fault(
        db_session,
        fault.id
    )

    assert (
        first_result["workflow_execution_id"]
        == second_result["workflow_execution_id"]
    )

    assert second_result["status"] == "awaiting_owner_action"

    assert db_session.query(WorkflowExecution).count() == 1
    assert db_session.query(DiagnosticReport).count() == 1
    assert db_session.query(RiskAssessment).count() == 1
    assert db_session.query(AgentExecutionLog).count() == 2


def test_orchestrator_rejects_resolved_fault(
    db_session
):
    fault = get_test_fault(db_session)

    fault.status = "resolved"
    db_session.commit()

    with pytest.raises(
        ValueError,
        match="resolved fault"
    ):
        MasterOrchestrator.process_fault(
            db_session,
            fault.id
        )

    assert db_session.query(WorkflowExecution).count() == 0
    assert db_session.query(AgentExecutionLog).count() == 0


def test_orchestrator_records_workflow_failure(
    db_session,
    monkeypatch
):
    fault = get_test_fault(db_session)

    def fail_diagnosis(db, fault_event_id):
        raise RuntimeError("Simulated diagnostic failure.")

    monkeypatch.setattr(
        DiagnosticService,
        "diagnose_fault",
        staticmethod(fail_diagnosis)
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated diagnostic failure."
    ):
        MasterOrchestrator.process_fault(
            db_session,
            fault.id
        )

    workflow = db_session.query(WorkflowExecution).one()

    assert workflow.status == "failed"
    assert workflow.current_step == "fault_diagnosis"
    assert workflow.retry_count == 0
    assert workflow.completed_at is not None
    assert "Simulated diagnostic failure." in workflow.error_details

    log = db_session.query(AgentExecutionLog).one()

    assert log.agent_name == "Fault Diagnosis Agent"
    assert log.status == "failed"
    assert "Simulated diagnostic failure." in log.error_details

    assert db_session.query(DiagnosticReport).count() == 0
    assert db_session.query(RiskAssessment).count() == 0


def test_orchestrator_retries_failed_diagnosis(
    db_session,
    monkeypatch
):
    fault = get_test_fault(db_session)

    def fail_diagnosis(db, fault_event_id):
        raise RuntimeError("Temporary diagnosis failure.")

    monkeypatch.setattr(
        DiagnosticService,
        "diagnose_fault",
        staticmethod(fail_diagnosis)
    )

    with pytest.raises(RuntimeError):
        MasterOrchestrator.process_fault(
            db_session,
            fault.id
        )

    workflow = db_session.query(WorkflowExecution).one()

    assert workflow.status == "failed"
    assert workflow.retry_count == 0

    # Restore the real diagnosis service.
    monkeypatch.undo()

    result = MasterOrchestrator.retry_failed_workflow(
        db_session,
        workflow.id
    )

    assert result["status"] == "awaiting_owner_action"

    workflow = db_session.get(WorkflowExecution, workflow.id)

    assert workflow.retry_count == 1
    assert workflow.current_step == "awaiting_owner_action"

    assert db_session.query(DiagnosticReport).count() == 1
    assert db_session.query(RiskAssessment).count() == 1

    logs = (
        db_session.query(AgentExecutionLog)
        .filter_by(workflow_execution_id=workflow.id)
        .all()
    )

    assert len(logs) == 3
    assert sum(log.status == "failed" for log in logs) == 1


def test_orchestrator_resumes_at_risk_assessment(
    db_session,
    monkeypatch
):
    fault = get_test_fault(db_session)

    def fail_risk_assessment(
        db,
        fault_event_id,
        diagnostic_report_id
    ):
        raise RuntimeError("Temporary risk assessment failure.")

    monkeypatch.setattr(
        RiskAssessmentService,
        "assess_fault",
        staticmethod(fail_risk_assessment)
    )

    with pytest.raises(RuntimeError):
        MasterOrchestrator.process_fault(
            db_session,
            fault.id
        )

    workflow = db_session.query(WorkflowExecution).one()

    assert workflow.status == "failed"
    assert workflow.current_step == "risk_assessment"
    assert workflow.retry_count == 0

    assert db_session.query(DiagnosticReport).count() == 1
    assert db_session.query(RiskAssessment).count() == 0

    # Restore the real risk assessment service.
    monkeypatch.undo()

    result = MasterOrchestrator.retry_failed_workflow(
        db_session,
        workflow.id
    )

    assert result["status"] == "awaiting_owner_action"

    workflow = db_session.get(WorkflowExecution, workflow.id)

    assert workflow.retry_count == 1
    assert db_session.query(DiagnosticReport).count() == 1
    assert db_session.query(RiskAssessment).count() == 1

    logs = (
        db_session.query(AgentExecutionLog)
        .filter_by(workflow_execution_id=workflow.id)
        .all()
    )

    # Diagnosis ran only once. Risk assessment ran twice.
    assert len(logs) == 3

    diagnosis_logs = [
        log for log in logs
        if log.agent_name == "Fault Diagnosis Agent"
    ]

    risk_logs = [
        log for log in logs
        if log.agent_name == "Risk Assessment Agent"
    ]

    assert len(diagnosis_logs) == 1
    assert len(risk_logs) == 2


def test_orchestrator_stops_after_maximum_retries(
    db_session,
    monkeypatch
):
    fault = get_test_fault(db_session)

    def fail_diagnosis(db, fault_event_id):
        raise RuntimeError("Persistent diagnosis failure.")

    monkeypatch.setattr(
        DiagnosticService,
        "diagnose_fault",
        staticmethod(fail_diagnosis)
    )

    with pytest.raises(RuntimeError):
        MasterOrchestrator.process_fault(
            db_session,
            fault.id
        )

    workflow = db_session.query(WorkflowExecution).one()

    for expected_retry_count in range(1, 4):
        with pytest.raises(RuntimeError):
            MasterOrchestrator.retry_failed_workflow(
                db_session,
                workflow.id
            )

        db_session.refresh(workflow)

        assert workflow.status == "failed"
        assert workflow.retry_count == expected_retry_count

    log_count_before = (
        db_session.query(AgentExecutionLog)
        .filter_by(workflow_execution_id=workflow.id)
        .count()
    )

    result = MasterOrchestrator.retry_failed_workflow(
        db_session,
        workflow.id
    )

    assert result["status"] == "failed"
    assert workflow.retry_count == 3

    log_count_after = (
        db_session.query(AgentExecutionLog)
        .filter_by(workflow_execution_id=workflow.id)
        .count()
    )

    assert log_count_after == log_count_before



def test_pending_workflow_can_only_be_claimed_once(db_session):
    from app.repositories.workflow_execution_repository import (
        WorkflowExecutionRepository
    )

    fault = get_test_fault(db_session)

    workflow = WorkflowExecutionRepository.create(
        db_session,
        {
            "workflow_id": "test-pending-claim",
            "workflow_type": MasterOrchestrator.WORKFLOW_TYPE,
            "vehicle_id": fault.vehicle_id,
            "trigger_event": "new_fault_detected",
            "current_step": "initializing",
            "status": "pending",
            "idempotency_key": "test-pending-claim-key"
        }
    )

    first_claim = WorkflowExecutionRepository.claim_pending(
        db_session,
        workflow.id
    )

    second_claim = WorkflowExecutionRepository.claim_pending(
        db_session,
        workflow.id
    )

    assert first_claim is not None
    assert first_claim.status == "running"
    assert second_claim is None

    db_session.refresh(workflow)
    assert workflow.status == "running"


def test_failed_workflow_can_only_be_claimed_once(db_session):
    from app.repositories.workflow_execution_repository import (
        WorkflowExecutionRepository
    )

    fault = get_test_fault(db_session)

    workflow = WorkflowExecutionRepository.create(
        db_session,
        {
            "workflow_id": "test-failed-claim",
            "workflow_type": MasterOrchestrator.WORKFLOW_TYPE,
            "vehicle_id": fault.vehicle_id,
            "trigger_event": "new_fault_detected",
            "current_step": "fault_diagnosis",
            "status": "failed",
            "retry_count": 0,
            "idempotency_key": "test-failed-claim-key"
        }
    )

    first_claim = WorkflowExecutionRepository.claim_failed(
        db_session,
        workflow.id,
        max_retries=3
    )

    second_claim = WorkflowExecutionRepository.claim_failed(
        db_session,
        workflow.id,
        max_retries=3
    )

    assert first_claim is not None
    assert first_claim.status == "running"
    assert first_claim.retry_count == 1
    assert second_claim is None

    db_session.refresh(workflow)

    assert workflow.status == "running"
    assert workflow.retry_count == 1
