
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentDecision
)
from app.schemas.appointment import ServiceCentreDecision
from app.services.appointment_service import AppointmentService


router = APIRouter(
    prefix="/appointments",
    tags=["Appointments"]
)


@router.post(
    "/",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_appointment(
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_database)
):

    try:
        return AppointmentService.create_appointment(
            db,
            appointment_data
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )


@router.get(
    "/{appointment_id}",
    response_model=AppointmentResponse
)
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_database)
):

    from app.repositories.appointment_repository import (
        AppointmentRepository
    )

    appointment = AppointmentRepository.get_by_id(
        db,
        appointment_id
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found."
        )

    return appointment


@router.post(
    "/{appointment_id}/decision",
    response_model=AppointmentResponse
)
def decide_appointment(
    appointment_id: int,
    decision: AppointmentDecision,
    db: Session = Depends(get_database)
):

    try:
        return AppointmentService.decide_appointment(
            db,
            appointment_id,
            decision
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )



@router.post("/{appointment_id}/service-centre-decision")
def service_centre_decision(
    appointment_id: int,
    decision: ServiceCentreDecision,
    db: Session = Depends(get_database)
):
    try:
        appointment = AppointmentService.decide_by_service_centre(
            db,
            appointment_id,
            decision
        )

        return AppointmentResponse.model_validate(appointment)

    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )
