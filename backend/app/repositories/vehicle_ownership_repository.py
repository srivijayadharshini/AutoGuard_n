
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.vehicle_ownership import VehicleOwnership


class VehicleOwnershipRepository:

    @staticmethod
    def create(
        db: Session,
        ownership_data: dict
    ) -> VehicleOwnership:
        ownership = VehicleOwnership(**ownership_data)

        db.add(ownership)
        db.commit()
        db.refresh(ownership)

        return ownership

    @staticmethod
    def get_by_id(
        db: Session,
        ownership_id: int
    ) -> VehicleOwnership | None:
        statement = select(VehicleOwnership).where(
            VehicleOwnership.id == ownership_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_active_ownership(
        db: Session,
        vehicle_id: int
    ) -> VehicleOwnership | None:
        statement = select(VehicleOwnership).where(
            VehicleOwnership.vehicle_id == vehicle_id,
            VehicleOwnership.end_date.is_(None)
        )

        return db.scalar(statement)

    @staticmethod
    def get_vehicle_history(
        db: Session,
        vehicle_id: int
    ) -> list[VehicleOwnership]:
        statement = (
            select(VehicleOwnership)
            .where(VehicleOwnership.vehicle_id == vehicle_id)
            .order_by(VehicleOwnership.start_date.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def transfer_ownership(
        db: Session,
        current_ownership: VehicleOwnership,
        new_owner_id: int,
        transfer_date: date,
        transfer_reason: str | None = None
    ) -> VehicleOwnership:

        try:
            current_ownership.end_date = transfer_date

            new_ownership = VehicleOwnership(
                vehicle_id=current_ownership.vehicle_id,
                owner_id=new_owner_id,
                start_date=transfer_date,
                transfer_reason=transfer_reason
            )

            db.add(new_ownership)
            db.commit()
            db.refresh(new_ownership)

            return new_ownership

        except Exception:
            db.rollback()
            raise
