
from sqlalchemy.orm import Session

from app.models.fault_event import FaultEvent
from app.repositories.fault_event_repository import FaultEventRepository
from app.repositories.vehicle_repository import VehicleRepository


class FaultService:

    @staticmethod
    def get_fault(
        db: Session,
        fault_id: int
    ) -> FaultEvent:

        fault = FaultEventRepository.get_by_id(
            db,
            fault_id
        )

        if fault is None:
            raise LookupError("Fault event not found.")

        return fault

    @staticmethod
    def get_vehicle_history(
        db: Session,
        vehicle_id: int,
        limit: int = 100
    ) -> list[FaultEvent]:

        vehicle = VehicleRepository.get_by_id(
            db,
            vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        if not 1 <= limit <= 1000:
            raise ValueError("Limit must be between 1 and 1000.")

        return FaultEventRepository.get_vehicle_faults(
            db,
            vehicle_id,
            limit
        )

    @staticmethod
    def get_active_faults(
        db: Session,
        vehicle_id: int
    ) -> list[FaultEvent]:

        vehicle = VehicleRepository.get_by_id(
            db,
            vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        return FaultEventRepository.get_active_faults(
            db,
            vehicle_id
        )
