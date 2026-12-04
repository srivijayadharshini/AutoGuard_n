
import math

from sqlalchemy.orm import Session

from app.repositories.telemetry_repository import TelemetryRepository
from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.telemetry import TelemetryCreate
from app.services.fault_detection_service import FaultDetectionService
from app.agents.master_orchestrator import MasterOrchestrator


class TelemetryService:

    @staticmethod
    def record_telemetry(
        db: Session,
        telemetry_data: TelemetryCreate
    ):

        vehicle = VehicleRepository.get_by_id(
            db,
            telemetry_data.vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        data = telemetry_data.model_dump()

        data["source"] = data["source"].strip().lower()

        if not data["source"]:
            raise ValueError("Telemetry source cannot be empty.")

        non_negative_fields = [
            "vibration_level",
            "battery_voltage",
            "engine_rpm",
            "vehicle_speed",
            "odometer_reading"
        ]

        for field, value in data.items():

            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(
                    f"{field} must be a finite number."
                )

            if field in non_negative_fields and value is not None:
                if value < 0:
                    raise ValueError(
                        f"{field} cannot be negative."
                    )

        telemetry = TelemetryRepository.create(db, data)

        affected_faults, newly_detected_faults = (
            FaultDetectionService.analyze_telemetry_with_new_faults(
                db,
                telemetry
            )
        )

        orchestration_results = []

        for fault in newly_detected_faults:
            result = MasterOrchestrator.process_fault(
                db,
                fault.id
            )

            orchestration_results.append(result)

        telemetry.orchestration_results = orchestration_results

        return telemetry

    @staticmethod
    def get_telemetry(
        db: Session,
        telemetry_id: int
    ):

        telemetry = TelemetryRepository.get_by_id(
            db,
            telemetry_id
        )

        if telemetry is None:
            raise LookupError("Telemetry record not found.")

        return telemetry

    @staticmethod
    def get_vehicle_history(
        db: Session,
        vehicle_id: int,
        limit: int = 100
    ):

        vehicle = VehicleRepository.get_by_id(
            db,
            vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        if not 1 <= limit <= 1000:
            raise ValueError(
                "Telemetry history limit must be between 1 and 1000."
            )

        return TelemetryRepository.get_vehicle_history(
            db,
            vehicle_id,
            limit
        )

    @staticmethod
    def get_latest_telemetry(
        db: Session,
        vehicle_id: int
    ):

        vehicle = VehicleRepository.get_by_id(
            db,
            vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        return TelemetryRepository.get_latest_by_vehicle(
            db,
            vehicle_id
        )
