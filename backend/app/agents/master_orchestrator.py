
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.agents.agent_runner import AgentRunner
from app.agents.fault_diagnosis_agent import FaultDiagnosisAgent
from app.agents.risk_assessment_agent import RiskAssessmentAgent

from app.repositories.fault_event_repository import FaultEventRepository
from app.repositories.diagnostic_report_repositories import (
    DiagnosticReportRepository
)
from app.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository
)


class MasterOrchestrator:

    WORKFLOW_TYPE = "autonomous_predictive_maintenance"
    WORKFLOW_VERSION = "v1"
    MAX_RETRIES = 3

    @staticmethod
    def process_fault(
        db: Session,
        fault_event_id: int
    ) -> dict:

        if (
            not isinstance(fault_event_id, int)
            or isinstance(fault_event_id, bool)
            or fault_event_id <= 0
        ):
            raise ValueError("A valid fault_event_id is required.")

        fault = FaultEventRepository.get_by_id(
            db,
            fault_event_id
        )

        if fault is None:
            raise LookupError("Fault event not found.")

        if fault.status.strip().lower() == "resolved":
            raise ValueError(
                "Cannot start a maintenance workflow for a resolved fault."
            )

        idempotency_key = (
            f"fault:{fault.id}:maintenance:"
            f"{MasterOrchestrator.WORKFLOW_VERSION}"
        )

        workflow = (
            WorkflowExecutionRepository.get_by_idempotency_key(
                db,
                idempotency_key
            )
        )

        if workflow is None:
            workflow = WorkflowExecutionRepository.create(
                db,
                {
                    "workflow_id": idempotency_key,
                    "workflow_type": MasterOrchestrator.WORKFLOW_TYPE,
                    "vehicle_id": fault.vehicle_id,
                    "trigger_event": "new_fault_detected",
                    "current_step": "initializing",
                    "status": "pending",
                    "idempotency_key": idempotency_key
                }
            )

        claimed_workflow = (
            WorkflowExecutionRepository.claim_pending(
                db,
                workflow.id
            )
        )

        if claimed_workflow is None:
            existing = WorkflowExecutionRepository.get_by_id(
                db,
                workflow.id
            )

            return MasterOrchestrator._existing_workflow_result(
                existing
            )

        return MasterOrchestrator._execute_claimed_workflow(
            db,
            claimed_workflow,
            fault,
            "fault_diagnosis"
        )

    @staticmethod
    def retry_failed_workflow(
        db: Session,
        workflow_execution_id: int
    ) -> dict:

        if (
            not isinstance(workflow_execution_id, int)
            or isinstance(workflow_execution_id, bool)
            or workflow_execution_id <= 0
        ):
            raise ValueError(
                "A valid workflow_execution_id is required."
            )

        workflow = WorkflowExecutionRepository.get_by_id(
            db,
            workflow_execution_id
        )

        if workflow is None:
            raise LookupError("Workflow execution not found.")

        if workflow.workflow_type != MasterOrchestrator.WORKFLOW_TYPE:
            raise ValueError("Unsupported workflow type.")

        key = workflow.idempotency_key

        prefix = "fault:"
        suffix = f":maintenance:{MasterOrchestrator.WORKFLOW_VERSION}"

        if (
            not isinstance(key, str)
            or not key.startswith(prefix)
            or not key.endswith(suffix)
        ):
            raise ValueError(
                "Workflow does not contain a valid fault reference."
            )

        fault_id_text = key[len(prefix):-len(suffix)]

        if not fault_id_text.isdigit():
            raise ValueError(
                "Workflow contains an invalid fault reference."
            )

        fault_event_id = int(fault_id_text)

        fault = FaultEventRepository.get_by_id(
            db,
            fault_event_id
        )

        if fault is None:
            raise LookupError("Workflow fault event no longer exists.")

        if fault.vehicle_id != workflow.vehicle_id:
            raise ValueError(
                "Workflow vehicle does not match its fault event."
            )

        if fault.status.strip().lower() == "resolved":
            raise ValueError(
                "Cannot retry a workflow for a resolved fault."
            )

        claimed_workflow = (
            WorkflowExecutionRepository.claim_failed(
                db,
                workflow.id,
                MasterOrchestrator.MAX_RETRIES
            )
        )

        if claimed_workflow is None:
            existing = WorkflowExecutionRepository.get_by_id(
                db,
                workflow.id
            )

            return MasterOrchestrator._existing_workflow_result(
                existing
            )

        return MasterOrchestrator._execute_claimed_workflow(
            db,
            claimed_workflow,
            fault,
            claimed_workflow.current_step
        )

    @staticmethod
    def _execute_claimed_workflow(
        db: Session,
        workflow,
        fault,
        start_step: str
    ) -> dict:

        try:
            if start_step == "fault_diagnosis":

                WorkflowExecutionRepository.update(
                    db,
                    workflow,
                    {
                        "current_step": "fault_diagnosis"
                    }
                )

                diagnosis_result = AgentRunner.run(
                    db,
                    FaultDiagnosisAgent(),
                    workflow.id,
                    {
                        "fault_event_id": fault.id
                    }
                )

                diagnostic_report_id = (
                    diagnosis_result["output"]["diagnostic_report_id"]
                )

            elif start_step == "risk_assessment":

                diagnosis_result = None

                diagnostic_report = (
                    DiagnosticReportRepository.get_latest_by_fault_event(
                        db,
                        fault.id
                    )
                )

                if diagnostic_report is None:
                    # Recover safely if the previous diagnosis
                    # did not leave a persisted report.
                    WorkflowExecutionRepository.update(
                        db,
                        workflow,
                        {
                            "current_step": "fault_diagnosis"
                        }
                    )

                    diagnosis_result = AgentRunner.run(
                        db,
                        FaultDiagnosisAgent(),
                        workflow.id,
                        {
                            "fault_event_id": fault.id
                        }
                    )

                    diagnostic_report_id = (
                        diagnosis_result["output"]["diagnostic_report_id"]
                    )

                else:
                    diagnostic_report_id = diagnostic_report.id

            else:
                raise ValueError(
                    f"Unsupported recovery step: {start_step}"
                )

            WorkflowExecutionRepository.update(
                db,
                workflow,
                {
                    "current_step": "risk_assessment"
                }
            )

            risk_result = AgentRunner.run(
                db,
                RiskAssessmentAgent(),
                workflow.id,
                {
                    "fault_event_id": fault.id,
                    "diagnostic_report_id": diagnostic_report_id
                }
            )

            WorkflowExecutionRepository.update(
                db,
                workflow,
                {
                    "current_step": "awaiting_owner_action",
                    "status": "awaiting_owner_action",
                    "error_details": None,
                    "completed_at": None
                }
            )

            return {
                "workflow_execution_id": workflow.id,
                "workflow_id": workflow.workflow_id,
                "status": workflow.status,
                "current_step": workflow.current_step,
                "fault_event_id": fault.id,
                "diagnosis": diagnosis_result,
                "risk_assessment": risk_result,
                "next_action": (
                    "Prepare an owner-friendly service proposal. "
                    "Wait for owner acceptance before notifying "
                    "the service centre."
                )
            }

        except Exception as exc:

            # Preserve the exact failed step for recovery.
            # retry_count is incremented only by claim_failed().
            WorkflowExecutionRepository.update(
                db,
                workflow,
                {
                    "status": "failed",
                    "error_details": (
                        f"{type(exc).__name__}: {str(exc)}"
                    ),
                    "completed_at": datetime.now(timezone.utc)
                }
            )

            raise

    @staticmethod
    def _existing_workflow_result(
        workflow
    ) -> dict:

        return {
            "workflow_execution_id": workflow.id,
            "workflow_id": workflow.workflow_id,
            "status": workflow.status,
            "current_step": workflow.current_step,
            "message": (
                "An existing workflow was found. "
                "It was not executed again."
            )
        }
