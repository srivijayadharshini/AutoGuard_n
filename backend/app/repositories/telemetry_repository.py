
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.telemetry_record import TelemetryRecord


class TelemetryRepository:

    @staticmethod
    def create(
        db: Session,
        telemetry_data: dict
    ) -> TelemetryRecord:

        telemetry = TelemetryRecord(**telemetry_data)

        try:
            db.add(telemetry)
            db.commit()
            db.refresh(telemetry)

            return telemetry

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        telemetry_id: int
    ) -> TelemetryRecord | None:

        statement = select(TelemetryRecord).where(
            TelemetryRecord.id == telemetry_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_vehicle_history(
        db: Session,
        vehicle_id: int,
        limit: int = 100
    ) -> list[TelemetryRecord]:

        statement = (
            select(TelemetryRecord)
            .where(TelemetryRecord.vehicle_id == vehicle_id)
            .order_by(
                TelemetryRecord.recorded_at.desc(),
                TelemetryRecord.id.desc()
            )
            .limit(limit)
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_latest_by_vehicle(
        db: Session,
        vehicle_id: int
    ) -> TelemetryRecord | None:

        statement = (
            select(TelemetryRecord)
            .where(TelemetryRecord.vehicle_id == vehicle_id)
            .order_by(
                TelemetryRecord.recorded_at.desc(),
                TelemetryRecord.id.desc()
            )
            .limit(1)
        )

        return db.scalar(statement)
