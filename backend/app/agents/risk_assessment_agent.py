
from time import perf_counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent
from app.models.risk_assessment import RiskAssessment
from app.services.risk_assessment_service import RiskAssessmentService


class RiskAssessmentAgent(BaseAgent):

    agent_name = "Risk Assessment Agent"
    agent_role = "Vehicle risk evaluation and maintenance prioritization"

    def execute(
        self,
        db: Session,
        context: dict
    ) -> dict:

        fault_event_id = context.get("fault_event_id")
        diagnostic_report_id = context.get("diagnostic_report_id")

        if (
            not isinstance(fault_event_id, int)
            or isinstance(fault_event_id, bool)
            or fault_event_id <= 0
        ):
            raise ValueError(
                "A valid fault_event_id is required."
            )

        if (
            not isinstance(diagnostic_report_id, int)
            or isinstance(diagnostic_report_id, bool)
            or diagnostic_report_id <= 0
        ):
            raise ValueError(
                "A valid diagnostic_report_id is required."
            )

        started_at = perf_counter()

        statement = (
            select(RiskAssessment)
            .where(
                RiskAssessment.fault_event_id == fault_event_id,
                RiskAssessment.diagnostic_report_id == diagnostic_report_id
            )
            .order_by(RiskAssessment.created_at.desc())
            .limit(1)
        )

        assessment = db.scalar(statement)

        result_reused = assessment is not None

        if assessment is None:
            assessment = RiskAssessmentService.assess_fault(
                db,
                fault_event_id,
                diagnostic_report_id
            )

        duration_ms = round(
            (perf_counter() - started_at) * 1000
        )

        return {
            "status": "completed",
            "decision": (
                f"Existing assessment reused. Maintenance priority: "
                f"{assessment.maintenance_priority}."
                if result_reused
                else f"Maintenance priority classified as "
                f"{assessment.maintenance_priority}."
            ),
            "output": {
                "risk_assessment_id": assessment.id,
                "fault_event_id": assessment.fault_event_id,
                "diagnostic_report_id": assessment.diagnostic_report_id,
                "risk_score": assessment.risk_score,
                "risk_category": assessment.risk_category,
                "maintenance_priority": (
                    assessment.maintenance_priority
                ),
                "immediate_service_required": (
                    assessment.immediate_service_required
                ),
                "assessment_explanation": (
                    assessment.assessment_explanation
                ),
                "scoring_method": "demonstration_rule_based",
                "result_reused": result_reused
            },
            "execution_duration_ms": duration_ms
        }
