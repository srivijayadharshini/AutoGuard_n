from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.repair_record import RepairRecord


class RepairRecordRepository:

    @staticmethod
    def create(
        db: Session,
        repair_data: dict,
        commit: bool = True,
    ) -> RepairRecord:
        repair_record = RepairRecord(**repair_data)

        try:
            db.add(repair_record)
            db.flush()

            if commit:
                db.commit()
                db.refresh(repair_record)

            return repair_record

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        repair_record_id: int,
    ) -> RepairRecord | None:
        statement = select(RepairRecord).where(
            RepairRecord.id == repair_record_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_appointment(
        db: Session,
        appointment_id: int,
    ) -> RepairRecord | None:
        statement = select(RepairRecord).where(
            RepairRecord.appointment_id == appointment_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_vehicle(
        db: Session,
        vehicle_id: int,
    ) -> list[RepairRecord]:
        statement = (
            select(RepairRecord)
            .where(RepairRecord.vehicle_id == vehicle_id)
            .order_by(RepairRecord.created_at.desc())
        )
        return list(db.scalars(statement).all())
