from sqlalchemy.orm import Session

from app.repositories.repair_feedback_repository import (
    RepairFeedbackRepository,
)
from app.repositories.repair_record_repository import (
    RepairRecordRepository,
)
from app.repositories.rca_record_repository import (
    RCARecordRepository,
)


class RCARecordService:

    @staticmethod
    def create_rca_record(
        db: Session,
        rca_data,
    ):
        repair_record = RepairRecordRepository.get_by_id(
            db,
            rca_data.repair_record_id,
        )

        if repair_record is None:
            raise LookupError("Repair record not found.")

        if repair_record.repair_status != "completed":
            raise ValueError(
                "RCA can only be created for a completed repair."
            )

        feedback = RepairFeedbackRepository.get_by_repair_record(
            db,
            repair_record.id,
        )

        if feedback is None:
            raise ValueError(
                "Technician feedback is required before RCA creation."
            )

        existing_rca = RCARecordRepository.get_by_repair_record(
            db,
            repair_record.id,
        )

        if existing_rca is not None:
            raise ValueError(
                "An RCA record already exists for this repair."
            )

        rca_values = {
            "repair_record_id": repair_record.id,
            "fault_category": rca_data.fault_category,
            "identified_root_cause": rca_data.identified_root_cause,
            "contributing_factors": rca_data.contributing_factors,
            "analysis_method": rca_data.analysis_method,
            "confidence_level": rca_data.confidence_level,
            "manufacturing_related": rca_data.manufacturing_related,
            "analysis_status": "pending_review",
        }

        try:
            return RCARecordRepository.create(
                db,
                rca_values,
                commit=True,
            )
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_rca_record(
        db: Session,
        rca_record_id: int,
    ):
        rca_record = RCARecordRepository.get_by_id(
            db,
            rca_record_id,
        )

        if rca_record is None:
            raise LookupError("RCA record not found.")

        return rca_record

    @staticmethod
    def get_rca_by_repair_record(
        db: Session,
        repair_record_id: int,
    ):
        repair_record = RepairRecordRepository.get_by_id(
            db,
            repair_record_id,
        )

        if repair_record is None:
            raise LookupError("Repair record not found.")

        return RCARecordRepository.get_by_repair_record(
            db,
            repair_record_id,
        )
