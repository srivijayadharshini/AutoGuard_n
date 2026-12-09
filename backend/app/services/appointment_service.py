
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.service_centre import ServiceCentre

from app.repositories.appointment_repository import (
    AppointmentRepository
)
from app.repositories.vehicle_repository import (
    VehicleRepository
)
from app.repositories.fault_event_repository import (
    FaultEventRepository
)
from app.repositories.vehicle_ownership_repository import (
    VehicleOwnershipRepository
)

from app.services.notification_service import NotificationService

from app.schemas.appointment import ServiceCentreDecision


class AppointmentService:

    @staticmethod
    def create_appointment(
        db: Session,
        appointment_data
    ):

        vehicle = VehicleRepository.get_by_id(
            db,
            appointment_data.vehicle_id
        )

        if vehicle is None:
            raise LookupError("Vehicle not found.")

        fault = FaultEventRepository.get_by_id(
            db,
            appointment_data.fault_event_id
        )

        if fault is None:
            raise LookupError("Fault event not found.")

        if fault.vehicle_id != vehicle.id:
            raise ValueError(
                "The fault event does not belong to this vehicle."
            )

        if str(fault.status).strip().lower() == "resolved":
            raise ValueError(
                "An appointment cannot be created for a resolved fault."
            )

        ownership = VehicleOwnershipRepository.get_active_ownership(
            db,
            vehicle.id
        )

        if ownership is None:
            raise ValueError(
                "The vehicle does not have a current registered owner."
            )

        service_centre = db.get(
            ServiceCentre,
            appointment_data.service_centre_id
        )

        if service_centre is None:
            raise LookupError("Service centre not found.")

        if not service_centre.is_active:
            raise ValueError(
                "The selected service centre is inactive."
            )

        proposed_datetime = appointment_data.proposed_datetime

        if (
            proposed_datetime.tzinfo is None
            or proposed_datetime.utcoffset() is None
        ):
            raise ValueError(
                "Appointment datetime must include a timezone."
            )

        if proposed_datetime <= datetime.now(timezone.utc):
            raise ValueError(
                "Appointment datetime must be in the future."
            )

        appointment_data_dict = {
            "vehicle_id": vehicle.id,
            "owner_id": ownership.owner_id,
            "service_centre_id": service_centre.id,
            "fault_event_id": fault.id,
            "proposed_datetime": proposed_datetime,
            "confirmed_datetime": None,
            "status": "proposed",
            "owner_response": "pending",
            "owner_response_at": None,
            "service_notes": appointment_data.service_notes
        }

        try:
            appointment = AppointmentRepository.create(
                db,
                appointment_data_dict,
                commit=False
            )

            NotificationService.create_owner_notification(
                db,
                appointment,
                commit=False
            )

            db.commit()
            db.refresh(appointment)

            return appointment

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def decide_appointment(
        db: Session,
        appointment_id: int,
        decision,
        commit: bool = True,
    ):

        appointment = AppointmentRepository.get_by_id(
            db,
            appointment_id
        )

        if appointment is None:
            raise LookupError("Appointment not found.")

        response = str(
            decision.owner_response
        ).strip().lower()

        # Special case: owner responds to a service-centre
        # alternative appointment proposal.
        if appointment.status == "awaiting_owner_reconfirmation":

            if appointment.service_centre_response != "reschedule_requested":
                raise ValueError(
                    "No pending service-centre rescheduling request exists."
                )

            if response == "accepted":

                alternative_datetime = (
                    appointment.service_centre_proposed_datetime
                )

                if alternative_datetime is None:
                    raise ValueError(
                        "The alternative appointment datetime is missing."
                    )

                update_data = {
                    "proposed_datetime": alternative_datetime,
                    "service_centre_proposed_datetime": None,
                    "owner_response": "accepted",
                    "owner_response_at": datetime.now(timezone.utc),
                    "status": "owner_accepted_rescheduled"
                }

            elif response == "rejected":

                update_data = {
                    "owner_response": "rejected",
                    "owner_response_at": datetime.now(timezone.utc),
                    "status": "rejected"
                }

            else:
                raise ValueError(
                    "Please accept or reject the service-centre alternative."
                )

            try:
                updated_appointment = AppointmentRepository.update(
                    db,
                    appointment,
                    update_data,
                    commit=False
                )

                if commit:
                    db.commit()
                    db.refresh(updated_appointment)
                else:
                    db.flush()

                return updated_appointment

            except Exception:
                if commit:
                    db.rollback()
                raise

        # Normal owner decision workflow.
        current_response = str(
            appointment.owner_response
        ).strip().lower()

        if current_response not in (
            "pending",
            "reschedule_requested"
        ):
            raise ValueError(
                "This appointment has already received a final owner decision."
            )

        update_data = {
            "owner_response": response,
            "owner_response_at": datetime.now(timezone.utc)
        }

        if response == "accepted":

            update_data["status"] = "owner_accepted"

        elif response == "rejected":

            update_data["status"] = "rejected"

        elif response == "reschedule_requested":

            selected_datetime = decision.selected_datetime

            if selected_datetime is None:
                raise ValueError(
                    "A new appointment datetime is required."
                )

            if (
                selected_datetime.tzinfo is None
                or selected_datetime.utcoffset() is None
            ):
                raise ValueError(
                    "Selected datetime must include a timezone."
                )

            if selected_datetime <= datetime.now(timezone.utc):
                raise ValueError(
                    "Selected appointment datetime must be in the future."
                )

            update_data["proposed_datetime"] = selected_datetime
            update_data["status"] = "reschedule_requested"

        else:
            raise ValueError("Invalid owner response.")

        try:
            updated_appointment = AppointmentRepository.update(
                db,
                appointment,
                update_data,
                commit=False
            )

            # Notify the service centre only after owner acceptance.
            if response == "accepted":

                NotificationService.create_service_centre_notification(
                    db,
                    updated_appointment,
                    commit=False
                )

            if commit:
                db.commit()
                db.refresh(updated_appointment)
            else:
                db.flush()

            return updated_appointment

        except Exception:
            if commit:
                db.rollback()
            raise


    @staticmethod
    def decide_by_service_centre(
        db: Session,
        appointment_id: int,
        decision: ServiceCentreDecision,
        commit: bool = True,
    ):
        appointment = AppointmentRepository.get_by_id(
            db,
            appointment_id
        )

        if appointment is None:
            raise LookupError("Appointment not found.")

        is_initial_acceptance = (
            appointment.status == "owner_accepted"
            and appointment.owner_response == "accepted"
            and appointment.service_centre_response == "pending"
        )

        is_rescheduled_acceptance = (
            appointment.status == "owner_accepted_rescheduled"
            and appointment.owner_response == "accepted"
            and appointment.service_centre_response == "reschedule_requested"
        )

        if not (
            is_initial_acceptance
            or is_rescheduled_acceptance
        ):
            raise ValueError(
                "The owner must accept the appointment or the "
                "alternative date before the service centre can respond."
            )

        if (
            appointment.service_centre_response != "pending"
            and not is_rescheduled_acceptance
        ):
            raise ValueError(
                "The service centre has already responded."
            )

        service_centre = db.get(
            ServiceCentre,
            appointment.service_centre_id
        )

        if service_centre is None or not service_centre.is_active:
            raise ValueError(
                "The assigned service centre is unavailable."
            )

        response = str(
            decision.service_centre_response
        ).strip().lower()

        update_data = {
            "service_centre_response": response,
            "service_centre_response_at": datetime.now(timezone.utc),
            "service_centre_message": (
                decision.service_centre_message.strip()
                if decision.service_centre_message
                else None
            )
        }

        if response == "accepted":
            update_data["confirmed_datetime"] = (
                appointment.proposed_datetime
            )
            update_data["status"] = "confirmed"

        elif response == "rejected":
            update_data["status"] = "service_centre_rejected"

        elif response == "reschedule_requested":
            selected_datetime = decision.selected_datetime

            if selected_datetime is None:
                raise ValueError(
                    "An alternative appointment datetime is required."
                )

            if (
                selected_datetime.tzinfo is None
                or selected_datetime.utcoffset() is None
            ):
                raise ValueError(
                    "Alternative appointment datetime must include a timezone."
                )

            if selected_datetime <= datetime.now(timezone.utc):
                raise ValueError(
                    "Alternative appointment datetime must be in the future."
                )

            update_data[
                "service_centre_proposed_datetime"
            ] = selected_datetime

            update_data["status"] = "awaiting_owner_reconfirmation"

        else:
            raise ValueError("Invalid service-centre response.")

        try:
            updated_appointment = AppointmentRepository.update(
                db,
                appointment,
                update_data,
                commit=False
            )

            if commit:
                db.commit()
                db.refresh(updated_appointment)

            return updated_appointment

        except Exception:
            if commit:
                db.rollback()
            raise
