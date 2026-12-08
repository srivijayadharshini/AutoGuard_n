from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.repair_feedback import RepairFeedback


class RepairFeedbackRepository:

    @staticmethod
    def create(
        db: Session,
        feedback_data: dict,
        commit: bool = True,
    ) -> RepairFeedback:
        feedback = RepairFeedback(**feedback_data)

        try:
            db.add(feedback)
            db.flush()

            if commit:
                db.commit()
                db.refresh(feedback)

            return feedback

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        feedback_id: int,
    ) -> RepairFeedback | None:
        statement = select(RepairFeedback).where(
            RepairFeedback.id == feedback_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_repair_record(
        db: Session,
        repair_record_id: int,
    ) -> RepairFeedback | None:
        statement = select(RepairFeedback).where(
            RepairFeedback.repair_record_id == repair_record_id
        )
        return db.scalar(statement)
