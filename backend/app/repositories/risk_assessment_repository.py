
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.risk_assessment import RiskAssessment


class RiskAssessmentRepository:

    @staticmethod
    def create(
        db: Session,
        assessment_data: dict
    ) -> RiskAssessment:

        assessment = RiskAssessment(**assessment_data)

        db.add(assessment)
        db.commit()
        db.refresh(assessment)

        return assessment

    @staticmethod
    def get_by_id(
        db: Session,
        assessment_id: int
    ) -> RiskAssessment | None:

        statement = select(RiskAssessment).where(
            RiskAssessment.id == assessment_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_by_fault_event(
        db: Session,
        fault_event_id: int
    ) -> list[RiskAssessment]:

        statement = (
            select(RiskAssessment)
            .where(
                RiskAssessment.fault_event_id == fault_event_id
            )
            .order_by(RiskAssessment.created_at.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_latest_by_fault_event(
        db: Session,
        fault_event_id: int
    ) -> RiskAssessment | None:

        statement = (
            select(RiskAssessment)
            .where(
                RiskAssessment.fault_event_id == fault_event_id
            )
            .order_by(RiskAssessment.created_at.desc())
            .limit(1)
        )

        return db.scalar(statement)
