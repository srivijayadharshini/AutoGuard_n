
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.owner import Owner
from app.models.vehicle import Vehicle
from app.models.service_centre import ServiceCentre
from app.models.fault_event import FaultEvent

from app.repositories.notification_repository import (
    NotificationRepository
)


class NotificationService:

    @staticmethod
    def create_owner_notification(
        db: Session,
        appointment: Appointment,
        commit: bool = True
    ):

        owner = db.get(Owner, appointment.owner_id)
        vehicle = db.get(Vehicle, appointment.vehicle_id)
        fault = db.get(FaultEvent, appointment.fault_event_id)

        if owner is None or vehicle is None or fault is None:
            raise LookupError(
                "Owner, vehicle or fault information is missing."
            )

        if not owner.email:
            raise ValueError("Owner email address is missing.")

        subject = (
            f"AutoGuard Vehicle Service Alert - "
            f"{vehicle.registration_number}"
        )

        message = f"""
Dear {owner.full_name},

AutoGuard has identified a vehicle fault that requires
your attention.

VEHICLE DETAILS
Registration: {vehicle.registration_number}
Manufacturer: {vehicle.manufacturer}
Model: {vehicle.model_name}

FAULT DETAILS
Fault: {fault.fault_title}
Severity: {fault.severity}
Description: {fault.description}

SERVICE APPOINTMENT
Proposed date: {appointment.proposed_datetime}
Current status: {appointment.status}

Please review the appointment and respond through
the AutoGuard application.

Regards,
AutoGuard Autonomous Maintenance System
"""

        notification_data = {
            "vehicle_id": vehicle.id,
            "owner_id": owner.id,
            "appointment_id": appointment.id,
            "fault_event_id": fault.id,
            "recipient_type": "owner",
            "recipient_email": owner.email,
            "notification_type": "service_alert",
            "subject": subject,
            "message": message.strip(),
            "status": "pending",
            "idempotency_key": (
                f"appointment:{appointment.id}:owner:service_proposal:v1"
            )
        }

        return NotificationRepository.create(
            db,
            notification_data,
            commit=commit
        )

    @staticmethod
    def create_service_centre_notification(
        db: Session,
        appointment: Appointment,
        commit: bool = True
    ):

        vehicle = db.get(Vehicle, appointment.vehicle_id)
        fault = db.get(FaultEvent, appointment.fault_event_id)

        service_centre = db.get(
            ServiceCentre,
            appointment.service_centre_id
        )

        if (
            vehicle is None
            or fault is None
            or service_centre is None
        ):
            raise LookupError(
                "Vehicle, fault or service centre information is missing."
            )

        if not service_centre.email:
            raise ValueError(
                "Service centre email address is missing."
            )

        if appointment.owner_response != "accepted":
            raise ValueError(
                "Owner acceptance is required before notifying "
                "the service centre."
            )

        if appointment.status not in (
            "owner_accepted",
            "owner_accepted_rescheduled",
            "confirmed"
        ):
            raise ValueError(
                "Appointment is not eligible for service-centre notification."
            )

        subject = (
            f"AutoGuard Service Preparation - "
            f"{vehicle.registration_number}"
        )

        message = f"""
Dear Service Centre Team,

A vehicle has been approved for service through AutoGuard.

VEHICLE INFORMATION
Registration: {vehicle.registration_number}
Manufacturer: {vehicle.manufacturer}
Model: {vehicle.model_name}
Year: {vehicle.manufacturing_year}

FAULT DIAGNOSTIC INFORMATION
Fault code: {fault.fault_code}
Fault title: {fault.fault_title}
Severity: {fault.severity}
Risk score: {fault.risk_score}
Description: {fault.description}

SERVICE PREPARATION
Appointment date: {appointment.proposed_datetime}
Service notes: {appointment.service_notes or "No additional notes."}

TECHNICIAN ACTIONS
1. Inspect the reported fault.
2. Verify the diagnostic findings.
3. Identify probable root cause.
4. Record components requiring replacement.
5. Record repair actions and service outcome.

Please update the repair observations through AutoGuard.

Regards,
AutoGuard Service Coordination Agent
"""

        notification_data = {
    "vehicle_id": vehicle.id,
    "owner_id": appointment.owner_id,
    "appointment_id": appointment.id,
    "fault_event_id": fault.id,
    "recipient_type": "service_centre",
    "recipient_email": service_centre.email,
    "notification_type": "service_preparation",
    "subject": subject,
    "message": message.strip(),
    "status": "pending",
    "idempotency_key": (
        f"appointment:{appointment.id}:service_centre:service_preparation:v1"
    )
}

        return NotificationRepository.create(
            db,
            notification_data,
            commit=commit
        )