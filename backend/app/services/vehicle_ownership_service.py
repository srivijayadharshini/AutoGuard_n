
from datetime import date

from sqlalchemy.orm import Session

from app.models.owner import Owner
from app.models.vehicle import Vehicle
from app.repositories.vehicle_ownership_repository import (
    VehicleOwnershipRepository
)
from app.schemas.vehicle_ownership import VehicleOwnershipCreate


class VehicleOwnershipService:

    @staticmethod
    def register_initial_owner(
        db: Session,
        ownership_data: VehicleOwnershipCreate
    ):
        vehicle = db.get(Vehicle, ownership_data.vehicle_id)

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        owner = db.get(Owner, ownership_data.owner_id)

        if owner is None or not owner.is_active:
            raise LookupError("Active owner not found.")

        existing = (
            VehicleOwnershipRepository.get_active_ownership(
                db,
                ownership_data.vehicle_id
            )
        )

        if existing:
            raise ValueError(
                "This vehicle already has an active owner."
            )

        if ownership_data.start_date > date.today():
            raise ValueError(
                "Ownership start date cannot be in the future."
            )

        return VehicleOwnershipRepository.create(
            db,
            ownership_data.model_dump()
        )

    @staticmethod
    def get_current_owner(
        db: Session,
        vehicle_id: int
    ):
        vehicle = db.get(Vehicle, vehicle_id)

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        ownership = (
            VehicleOwnershipRepository.get_active_ownership(
                db,
                vehicle_id
            )
        )

        if ownership is None:
            raise LookupError(
                "No active owner is registered for this vehicle."
            )

        return ownership

    @staticmethod
    def get_ownership_history(
        db: Session,
        vehicle_id: int
    ):
        vehicle = db.get(Vehicle, vehicle_id)

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        return VehicleOwnershipRepository.get_vehicle_history(
            db,
            vehicle_id
        )

    @staticmethod
    def transfer_ownership(
        db: Session,
        vehicle_id: int,
        new_owner_id: int,
        transfer_date: date,
        transfer_reason: str | None = None
    ):
        vehicle = db.get(Vehicle, vehicle_id)

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        new_owner = db.get(Owner, new_owner_id)

        if new_owner is None or not new_owner.is_active:
            raise LookupError("Active new owner not found.")

        current_ownership = (
            VehicleOwnershipRepository.get_active_ownership(
                db,
                vehicle_id
            )
        )

        if current_ownership is None:
            raise LookupError(
                "No active ownership record exists for this vehicle."
            )

        if current_ownership.owner_id == new_owner_id:
            raise ValueError(
                "The new owner is already the current owner."
            )

        if transfer_date < current_ownership.start_date:
            raise ValueError(
                "Transfer date cannot be earlier than the current "
                "ownership start date."
            )

        if transfer_date > date.today():
            raise ValueError(
                "Transfer date cannot be in the future."
            )

        return VehicleOwnershipRepository.transfer_ownership(
            db=db,
            current_ownership=current_ownership,
            new_owner_id=new_owner_id,
            transfer_date=transfer_date,
            transfer_reason=transfer_reason
        )
