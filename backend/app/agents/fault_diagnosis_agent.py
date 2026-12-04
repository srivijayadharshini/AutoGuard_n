
from time import perf_counter

from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent
from app.repositories.diagnostic_report_repositories import (
    DiagnosticReportRepository,
)
from app.services.diagnostic_service import DiagnosticService


class FaultDiagnosisAgent(BaseAgent):

    agent_name = "Fault Diagnosis Agent"
    agent_role = "Fault analysis and diagnostic report generation"

    def execute(
        self,
        db: Session,
        context: dict
    ) -> dict:

        fault_event_id = context.get("fault_event_id")

        if (
            not isinstance(fault_event_id, int)
            or isinstance(fault_event_id, bool)
            or fault_event_id <= 0
        ):
            raise ValueError(
                "A valid fault_event_id is required."
            )

        started_at = perf_counter()

        report = (
            DiagnosticReportRepository.get_latest_by_fault_event(
                db,
                fault_event_id
            )
        )

        result_reused = report is not None

        if report is None:
            report = DiagnosticService.diagnose_fault(
                db,
                fault_event_id
            )

        duration_ms = round(
            (perf_counter() - started_at) * 1000
        )

        return {
            "status": "completed",
            "decision": (
                "Existing diagnostic report reused."
                if result_reused
                else "Diagnostic report generated successfully."
            ),
            "output": {
                "fault_event_id": report.fault_event_id,
                "diagnostic_report_id": report.id,
                "probable_cause": report.probable_cause,
                "diagnosis_details": report.diagnosis_details,
                "recommended_action": report.recommended_action,
                "urgency_level": report.urgency_level,
                "confidence_score": report.confidence_score,
                "estimated_rul_days": report.estimated_rul_days,
                "model_version": report.model_version,
                "result_reused": result_reused
            },
            "execution_duration_ms": duration_ms
        }
