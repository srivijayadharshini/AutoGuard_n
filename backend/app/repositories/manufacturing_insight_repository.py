from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.manufacturing_insight import ManufacturingInsight


class ManufacturingInsightRepository:

    @staticmethod
    def create(
        db: Session,
        insight_data: dict,
        commit: bool = True,
    ) -> ManufacturingInsight:
        insight = ManufacturingInsight(**insight_data)

        try:
            db.add(insight)
            db.flush()

            if commit:
                db.commit()
                db.refresh(insight)

            return insight

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        insight_id: int,
    ) -> ManufacturingInsight | None:
        statement = select(ManufacturingInsight).where(
            ManufacturingInsight.id == insight_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_rca_record(
        db: Session,
        rca_record_id: int,
    ) -> list[ManufacturingInsight]:
        statement = (
            select(ManufacturingInsight)
            .where(
                ManufacturingInsight.rca_record_id == rca_record_id
            )
            .order_by(ManufacturingInsight.created_at.desc())
        )
        return list(db.scalars(statement).all())

    @staticmethod
    def get_by_capa_action(
        db: Session,
        capa_action_id: int,
    ) -> list[ManufacturingInsight]:
        statement = (
            select(ManufacturingInsight)
            .where(
                ManufacturingInsight.capa_action_id == capa_action_id
            )
            .order_by(ManufacturingInsight.created_at.desc())
        )
        return list(db.scalars(statement).all())
