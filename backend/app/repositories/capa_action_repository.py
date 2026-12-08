from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.capa_action import CAPAAction


class CAPAActionRepository:

    @staticmethod
    def create(
        db: Session,
        capa_data: dict,
        commit: bool = True,
    ) -> CAPAAction:
        capa_action = CAPAAction(**capa_data)

        try:
            db.add(capa_action)
            db.flush()

            if commit:
                db.commit()
                db.refresh(capa_action)

            return capa_action

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        capa_action_id: int,
    ) -> CAPAAction | None:
        statement = select(CAPAAction).where(
            CAPAAction.id == capa_action_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_rca_record(
        db: Session,
        rca_record_id: int,
    ) -> list[CAPAAction]:
        statement = (
            select(CAPAAction)
            .where(CAPAAction.rca_record_id == rca_record_id)
            .order_by(CAPAAction.created_at.desc())
        )
        return list(db.scalars(statement).all())
