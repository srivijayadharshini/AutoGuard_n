from sqlalchemy.orm import Session

from app.repositories.capa_action_repository import CAPAActionRepository
from app.repositories.manufacturing_insight_repository import (
    ManufacturingInsightRepository,
)
from app.repositories.rca_record_repository import RCARecordRepository


class ManufacturingInsightService:

    @staticmethod
    def create_insight(
        db: Session,
        insight_data,
    ):
        rca_record_id = insight_data.rca_record_id
        capa_action_id = insight_data.capa_action_id

        if rca_record_id is None and capa_action_id is None:
            raise ValueError(
                "An RCA record or CAPA action reference is required."
            )

        rca_record = None
        capa_action = None

        if rca_record_id is not None:
            rca_record = RCARecordRepository.get_by_id(
                db,
                rca_record_id,
            )

            if rca_record is None:
                raise LookupError("RCA record not found.")

        if capa_action_id is not None:
            capa_action = CAPAActionRepository.get_by_id(
                db,
                capa_action_id,
            )

            if capa_action is None:
                raise LookupError("CAPA action not found.")

        if (
            rca_record is not None
            and capa_action is not None
            and capa_action.rca_record_id != rca_record.id
        ):
            raise ValueError(
                "CAPA action does not belong to the specified RCA record."
            )

        insight_values = {
            "rca_record_id": rca_record.id if rca_record else None,
            "capa_action_id": capa_action.id if capa_action else None,
            "component_name": insight_data.component_name,
            "insight_category": insight_data.insight_category,
            "insight_title": insight_data.insight_title,
            "insight_description": insight_data.insight_description,
            "affected_vehicle_count": insight_data.affected_vehicle_count,
            "severity": insight_data.severity,
            "recommended_manufacturing_action": (
                insight_data.recommended_manufacturing_action
            ),
            "status": "pending_review",
        }

        try:
            return ManufacturingInsightRepository.create(
                db,
                insight_values,
                commit=True,
            )
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_insight(
        db: Session,
        insight_id: int,
    ):
        insight = ManufacturingInsightRepository.get_by_id(
            db,
            insight_id,
        )

        if insight is None:
            raise LookupError("Manufacturing insight not found.")

        return insight

    @staticmethod
    def get_insights_by_rca(
        db: Session,
        rca_record_id: int,
    ):
        rca_record = RCARecordRepository.get_by_id(
            db,
            rca_record_id,
        )

        if rca_record is None:
            raise LookupError("RCA record not found.")

        return ManufacturingInsightRepository.get_by_rca_record(
            db,
            rca_record_id,
        )

    @staticmethod
    def get_insights_by_capa(
        db: Session,
        capa_action_id: int,
    ):
        capa_action = CAPAActionRepository.get_by_id(
            db,
            capa_action_id,
        )

        if capa_action is None:
            raise LookupError("CAPA action not found.")

        return ManufacturingInsightRepository.get_by_capa_action(
            db,
            capa_action_id,
        )
