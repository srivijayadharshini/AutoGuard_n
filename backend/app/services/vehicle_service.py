
from sqlalchemy.orm import Session

from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.vehicle import VehicleCreate


class VehicleService:

    @staticmethod
    def register_vehicle(
        db: Session,
        vehicle_data: VehicleCreate
    ):
        registration_number = (
            vehicle_data.registration_number.strip().upper()
        )
        vin = vehicle_data.vin.strip().upper()

        existing_registration = (
            VehicleRepository.get_by_registration_number(
                db,
                registration_number
            )
        )

        if existing_registration:
            raise ValueError(
                "A vehicle with this registration number already exists."
            )

        existing_vin = VehicleRepository.get_by_vin(db, vin)

        if existing_vin:
            raise ValueError(
                "A vehicle with this VIN already exists."
            )

        data = vehicle_data.model_dump()
        data["registration_number"] = registration_number
        data["vin"] = vin

        return VehicleRepository.create(db, data)

    @staticmethod
    def get_vehicle(db: Session, vehicle_id: int):
        vehicle = VehicleRepository.get_by_id(db, vehicle_id)

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        return vehicle

    @staticmethod
    def get_all_vehicles(db: Session):
        return VehicleRepository.get_all(db)
