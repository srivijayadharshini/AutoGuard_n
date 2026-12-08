
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.fault_event_repository import FaultEventRepository
from app.repositories.repair_record_repository import RepairRecordRepository
from app.repositories.vehicle_repository import VehicleRepository


class RepairRecordService:

    @staticmethod
    def create_repair_record(
        db: Session,
        repair_data,
    ):
        appointment = AppointmentRepository.get_by_id(
            db,
            repair_data.appointment_id,
        )

        if appointment is None:
            raise LookupError("Appointment not found.")

        if appointment.status != "confirmed":
            raise ValueError(
                "A repair record can only be created for a confirmed appointment."
            )

        if appointment.vehicle_id != repair_data.vehicle_id:
            raise ValueError(
                "The appointment does not belong to the submitted vehicle."
            )

        if appointment.fault_event_id != repair_data.fault_event_id:
            raise ValueError(
                "The appointment does not reference the submitted fault."
            )

        vehicle = VehicleRepository.get_by_id(
            db,
            repair_data.vehicle_id,
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        fault = FaultEventRepository.get_by_id(
            db,
            repair_data.fault_event_id,
        )

        if fault is None:
            raise LookupError("Fault event not found.")

        if fault.vehicle_id != vehicle.id:
            raise ValueError(
                "The fault event does not belong to this vehicle."
            )

        existing_record = RepairRecordRepository.get_by_appointment(
            db,
            appointment.id,
        )

        if existing_record is not None:
            raise ValueError(
                "A repair record already exists for this appointment."
            )

        now = datetime.now(timezone.utc)

        repair_status = repair_data.repair_status

        repair_record_data = {
            "appointment_id": appointment.id,
            "vehicle_id": vehicle.id,
            "fault_event_id": fault.id,
            "technician_name": repair_data.technician_name,
            "technician_observations": repair_data.technician_observations,
            "repair_action": repair_data.repair_action,
            "components_replaced": repair_data.components_replaced,
            "repair_status": repair_status,
            "repair_outcome": repair_data.repair_outcome,
            "started_at": (
                now
                if repair_status in ("in_progress", "completed", "failed")
                else None
            ),
            "completed_at": (
                now
                if repair_status in ("completed", "failed")
                else None
            ),
        }

        try:
            return RepairRecordRepository.create(
                db,
                repair_record_data,
                commit=True,
            )
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_repair_record(
        db: Session,
        repair_record_id: int,
    ):
        repair_record = RepairRecordRepository.get_by_id(
            db,
            repair_record_id,
        )

        if repair_record is None:
            raise LookupError("Repair record not found.")

        return repair_record

    @staticmethod
    def get_repair_record_by_appointment(
        db: Session,
        appointment_id: int,
    ):
        return RepairRecordRepository.get_by_appointment(
            db,
            appointment_id,
        )

    @staticmethod
    def get_repair_records_by_vehicle(
        db: Session,
        vehicle_id: int,
    ):
        vehicle = VehicleRepository.get_by_id(db, vehicle_id)

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        return RepairRecordRepository.get_by_vehicle(
            db,
            vehicle_id,
        )
