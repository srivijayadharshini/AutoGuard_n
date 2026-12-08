from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.rca_record import RCARecord


class RCARecordRepository:

    @staticmethod
    def create(
        db: Session,
        rca_data: dict,
        commit: bool = True,
    ) -> RCARecord:
        rca_record = RCARecord(**rca_data)

        try:
            db.add(rca_record)
            db.flush()

            if commit:
                db.commit()
                db.refresh(rca_record)

            return rca_record

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        rca_record_id: int,
    ) -> RCARecord | None:
        statement = select(RCARecord).where(
            RCARecord.id == rca_record_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_repair_record(
        db: Session,
        repair_record_id: int,
    ) -> RCARecord | None:
        statement = select(RCARecord).where(
            RCARecord.repair_record_id == repair_record_id
        )
        return db.scalar(statement)
