from sqlalchemy.orm import Session

from app.repositories.rca_record_repository import (
    RCARecordRepository,
)
from app.repositories.capa_action_repository import (
    CAPAActionRepository,
)


class CAPAActionService:

    @staticmethod
    def create_capa_action(
        db: Session,
        capa_data,
    ):
        rca_record = RCARecordRepository.get_by_id(
            db,
            capa_data.rca_record_id,
        )

        if rca_record is None:
            raise LookupError("RCA record not found.")

        capa_values = {
            "rca_record_id": rca_record.id,
            "action_type": capa_data.action_type,
            "action_description": capa_data.action_description,
            "responsible_department": capa_data.responsible_department,
            "responsible_person": capa_data.responsible_person,
            "priority": capa_data.priority,
            "status": "proposed",
            "due_date": capa_data.due_date,
        }

        try:
            return CAPAActionRepository.create(
                db,
                capa_values,
                commit=True,
            )
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_capa_action(
        db: Session,
        capa_action_id: int,
    ):
        capa_action = CAPAActionRepository.get_by_id(
            db,
            capa_action_id,
        )

        if capa_action is None:
            raise LookupError("CAPA action not found.")

        return capa_action

    @staticmethod
    def get_capa_actions_by_rca(
        db: Session,
        rca_record_id: int,
    ):
        rca_record = RCARecordRepository.get_by_id(
            db,
            rca_record_id,
        )

        if rca_record is None:
            raise LookupError("RCA record not found.")

        return CAPAActionRepository.get_by_rca_record(
            db,
            rca_record_id,
        )
