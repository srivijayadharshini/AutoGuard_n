
from sqlalchemy.orm import Session

from app.repositories.fault_event_repository import FaultEventRepository
from app.repositories.diagnostic_report_repositories import (
    DiagnosticReportRepository
)
from app.repositories.risk_assessment_repository import (
    RiskAssessmentRepository
)


class RiskAssessmentService:

    # Demonstration scoring floors based on diagnostic urgency.
    URGENCY_SCORE_FLOORS = {
        "critical": 90,
        "high": 70,
        "medium": 45,
        "low": 20
    }

    # Demonstration recurrence scoring.
    RECURRENCE_BONUS_PER_REPEAT = 5
    MAX_RECURRENCE_BONUS = 10

    @staticmethod
    def assess_fault(
        db: Session,
        fault_event_id: int,
        diagnostic_report_id: int
    ):

        # 1. Retrieve the fault event
        fault = FaultEventRepository.get_by_id(
            db,
            fault_event_id
        )

        if fault is None:
            raise LookupError("Fault event not found.")

        # 2. Retrieve the diagnostic report
        diagnostic = DiagnosticReportRepository.get_by_id(
            db,
            diagnostic_report_id
        )

        if diagnostic is None:
            raise LookupError("Diagnostic report not found.")

        # 3. Verify that both records belong to the same fault
        if diagnostic.fault_event_id != fault.id:
            raise ValueError(
                "Diagnostic report does not belong to this fault event."
            )

        # 4. Calculate the base risk score
        base_score = float(fault.risk_score or 0)
        base_score = max(0, min(100, base_score))

        # 5. Apply diagnostic urgency
        urgency = diagnostic.urgency_level.lower().strip()

        urgency_floor = (
            RiskAssessmentService.URGENCY_SCORE_FLOORS.get(
                urgency,
                20
            )
        )

        initial_score = max(base_score, urgency_floor)

        # 6. Calculate recurrence bonus
        occurrence_count = max(
            1,
            int(fault.occurrence_count or 1)
        )

        repeated_observations = occurrence_count - 1

        recurrence_bonus = min(
            repeated_observations
            * RiskAssessmentService.RECURRENCE_BONUS_PER_REPEAT,
            RiskAssessmentService.MAX_RECURRENCE_BONUS
        )

        # 7. Calculate final risk score
        risk_score = round(
            min(100, initial_score + recurrence_bonus),
            2
        )

        # 8. Classify risk
        if risk_score >= 90:
            risk_category = "critical"

        elif risk_score >= 70:
            risk_category = "high"

        elif risk_score >= 40:
            risk_category = "medium"

        else:
            risk_category = "low"

        # 9. Determine whether the fault is active
        fault_is_active = (
            fault.status.strip().lower() != "resolved"
        )

        # 10. Determine maintenance priority
        if fault_is_active and risk_score >= 85:
            maintenance_priority = "immediate"

        elif fault_is_active and risk_score >= 70:
            maintenance_priority = "urgent"

        elif fault_is_active and risk_score >= 40:
            maintenance_priority = "planned"

        else:
            maintenance_priority = "routine"

        # 11. Determine immediate service requirement
        immediate_service_required = (
            fault_is_active and risk_score >= 85
        )

        # 12. Prepare an explainable assessment
        assessment_explanation = (
            f"Assessment based on fault code {fault.fault_code}, "
            f"fault severity {fault.severity}, "
            f"base fault risk score {base_score}, "
            f"diagnostic urgency {diagnostic.urgency_level}, "
            f"and occurrence count {occurrence_count}. "
            f"Recurrence bonus applied: {recurrence_bonus}. "
            f"The resulting demonstration risk score is "
            f"{risk_score}/100. "
            f"Diagnostic recommendation: "
            f"{diagnostic.recommended_action} "
            f"Fault status: {fault.status}."
        )

        # 13. Save the assessment
        return RiskAssessmentRepository.create(
            db,
            {
                "fault_event_id": fault.id,
                "diagnostic_report_id": diagnostic.id,
                "risk_score": risk_score,
                "risk_category": risk_category,
                "maintenance_priority": maintenance_priority,
                "immediate_service_required": (
                    immediate_service_required
                ),
                "assessment_explanation": assessment_explanation
            }
        )

    @staticmethod
    def get_fault_history(
        db: Session,
        fault_event_id: int
    ):

        # Verify that the fault exists
        fault = FaultEventRepository.get_by_id(
            db,
            fault_event_id
        )

        if fault is None:
            raise LookupError("Fault event not found.")

        # Retrieve assessment history
        return RiskAssessmentRepository.get_by_fault_event(
            db,
            fault_event_id
        )



