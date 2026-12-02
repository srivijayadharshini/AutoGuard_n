
from sqlalchemy.orm import Session

from app.models.owner import Owner
from app.repositories.vehicle_repository import VehicleRepository
from app.repositories.vehicle_ownership_repository import (
    VehicleOwnershipRepository
)


class VehicleContextService:

    @staticmethod
    def get_vehicle_context(
        db: Session,
        vehicle_id: int
    ) -> dict:

        # Retrieve vehicle information
        vehicle = VehicleRepository.get_by_id(
            db,
            vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        # Retrieve the vehicle's active ownership record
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

        # Retrieve the current owner's information
        owner = db.get(Owner, ownership.owner_id)

        if owner is None or not owner.is_active:
            raise LookupError(
                "The current vehicle owner is unavailable or inactive."
            )

        return {
            "vehicle": vehicle,
            "owner": owner,
            "ownership": ownership
        }
