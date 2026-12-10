
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment


class AppointmentRepository:


    @staticmethod
    def create(
        db: Session,
        appointment_data: dict,
        commit: bool = True
    ) -> Appointment:

        appointment = Appointment(**appointment_data)

        try:
            db.add(appointment)
            db.flush()

            if commit:
                db.commit()
                db.refresh(appointment)

            return appointment

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        appointment_id: int
    ) -> Appointment | None:

        statement = select(Appointment).where(
            Appointment.id == appointment_id
        )

        return db.scalar(statement)
    
    @staticmethod
    def get_all(db: Session) -> list[Appointment]:
        statement = (
            select(Appointment)
            .order_by(Appointment.created_at.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_by_vehicle(
        db: Session,
        vehicle_id: int
    ) -> list[Appointment]:

        statement = (
            select(Appointment)
            .where(Appointment.vehicle_id == vehicle_id)
            .order_by(Appointment.created_at.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_by_owner(
        db: Session,
        owner_id: int
    ) -> list[Appointment]:

        statement = (
            select(Appointment)
            .where(Appointment.owner_id == owner_id)
            .order_by(Appointment.created_at.desc())
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def get_by_fault(
        db: Session,
        fault_event_id: int
    ) -> list[Appointment]:

        statement = (
            select(Appointment)
            .where(Appointment.fault_event_id == fault_event_id)
            .order_by(Appointment.created_at.desc())
        )

        return list(db.scalars(statement).all())


    @staticmethod
    def update(
        db: Session,
        appointment: Appointment,
        update_data: dict,
        commit: bool = True
    ) -> Appointment:

        try:
            for field, value in update_data.items():
                setattr(appointment, field, value)

            db.flush()

            if commit:
                db.commit()
                db.refresh(appointment)

            return appointment

        except Exception:
            db.rollback()
            raise
