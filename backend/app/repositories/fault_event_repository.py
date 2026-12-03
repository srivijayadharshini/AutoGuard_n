
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.fault_event import FaultEvent


class FaultEventRepository:

    @staticmethod
    def create(db: Session, fault_data: dict) -> FaultEvent:
        fault = FaultEvent(**fault_data)

        try:
            db.add(fault)
            db.commit()
            db.refresh(fault)
            return fault
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(db: Session, fault_id: int) -> FaultEvent | None:
        statement = select(FaultEvent).where(
            FaultEvent.id == fault_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_vehicle_faults(
        db: Session,
        vehicle_id: int,
        limit: int = 100
    ) -> list[FaultEvent]:

        statement = (
            select(FaultEvent)
            .where(FaultEvent.vehicle_id == vehicle_id)
            .order_by(
                FaultEvent.detected_at.desc(),
                FaultEvent.id.desc()
            )
            .limit(limit)
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_active_faults(
        db: Session,
        vehicle_id: int
    ) -> list[FaultEvent]:

        statement = (
            select(FaultEvent)
            .where(
                FaultEvent.vehicle_id == vehicle_id,
                FaultEvent.status != "resolved"
            )
            .order_by(FaultEvent.detected_at.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_active_by_code(
        db: Session,
        vehicle_id: int,
        fault_code: str
    ) -> FaultEvent | None:

        statement = (
            select(FaultEvent)
            .where(
                FaultEvent.vehicle_id == vehicle_id,
                FaultEvent.fault_code == fault_code,
                FaultEvent.status != "resolved"
            )
            .order_by(FaultEvent.detected_at.desc())
            .limit(1)
        )

        return db.scalar(statement)

    @staticmethod
    def update_observation(
        db: Session,
        fault: FaultEvent,
        telemetry_record_id: int,
        observed_at: datetime
    ) -> FaultEvent:

        try:
            fault.telemetry_record_id = telemetry_record_id
            fault.last_seen_at = observed_at
            fault.occurrence_count += 1

            db.commit()
            db.refresh(fault)
            return fault
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def resolve(
        db: Session,
        fault: FaultEvent,
        resolved_at: datetime
    ) -> FaultEvent:

        try:
            fault.status = "resolved"
            fault.resolved_at = resolved_at

            db.commit()
            db.refresh(fault)
            return fault
        except Exception:
            db.rollback()
            raise
