from sqlalchemy.orm import Session

from app.repositories.repair_feedback_repository import (
    RepairFeedbackRepository,
)
from app.repositories.repair_record_repository import (
    RepairRecordRepository,
)


class RepairFeedbackService:

    @staticmethod
    def submit_feedback(
        db: Session,
        feedback_data,
    ):
        repair_record = RepairRecordRepository.get_by_id(
            db,
            feedback_data.repair_record_id,
        )

        if repair_record is None:
            raise LookupError("Repair record not found.")

        if repair_record.repair_status != "completed":
            raise ValueError(
                "Feedback can only be submitted for a completed repair."
            )

        existing_feedback = (
            RepairFeedbackRepository.get_by_repair_record(
                db,
                repair_record.id,
            )
        )

        if existing_feedback is not None:
            raise ValueError(
                "Feedback has already been submitted for this repair."
            )

        feedback_values = {
            "repair_record_id": repair_record.id,
            "actual_fault_cause": feedback_data.actual_fault_cause,
            "technician_feedback": feedback_data.technician_feedback,
            "repair_effectiveness": feedback_data.repair_effectiveness,
            "issue_resolved": feedback_data.issue_resolved,
            "recurrence_observed": feedback_data.recurrence_observed,
            "additional_observations": feedback_data.additional_observations,
        }

        try:
            return RepairFeedbackRepository.create(
                db,
                feedback_values,
                commit=True,
            )
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_feedback(
        db: Session,
        feedback_id: int,
    ):
        feedback = RepairFeedbackRepository.get_by_id(
            db,
            feedback_id,
        )

        if feedback is None:
            raise LookupError("Repair feedback not found.")

        return feedback

    @staticmethod
    def get_feedback_by_repair_record(
        db: Session,
        repair_record_id: int,
    ):
        repair_record = RepairRecordRepository.get_by_id(
            db,
            repair_record_id,
        )

        if repair_record is None:
            raise LookupError("Repair record not found.")

        return RepairFeedbackRepository.get_by_repair_record(
            db,
            repair_record_id,
        )
