
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.models.audit_log import AuditLog
from app.repositories.appointment_repository import AppointmentRepository
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentDecision,
    ServiceCentreDecision,
)
from app.services.appointment_action_token_service import (
    AppointmentActionTokenService,
)
from app.services.appointment_service import AppointmentService


router = APIRouter(
    prefix="/appointments",
    tags=["Appointments"],
)


@router.get(
    "/",
    response_model=list[AppointmentResponse],
)
def list_appointments(
    db: Session = Depends(get_database),
):
    return AppointmentRepository.get_all(db)

@router.post(
    "/",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_appointment(
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_database),
):
    try:
        return AppointmentService.create_appointment(
            db,
            appointment_data,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.get(
    "/actions/service-centre/{token}",
    response_class=HTMLResponse,
)
def service_centre_acceptance_page(
    token: str,
    db: Session = Depends(get_database),
):
    """
    Display the service-centre acceptance page.

    GET requests must never change appointment status.
    """

    token_record = AppointmentActionTokenService.get_valid_token(
        db,
        token,
    )

    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="This appointment action link is invalid, expired, or already used.",
        )

    appointment = AppointmentRepository.get_by_id(
        db,
        token_record.appointment_id,
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    if (
        appointment.status != "owner_accepted"
        or appointment.owner_response != "accepted"
        or appointment.service_centre_response != "pending"
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This appointment is not awaiting service-centre acceptance.",
        )

    safe_token = escape(token)
    safe_appointment_id = escape(str(appointment.id))
    safe_datetime = escape(str(appointment.proposed_datetime))

    return HTMLResponse(
        content=f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>AutoGuard - Appointment Confirmation</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    background: #f4f6f8;
                    margin: 0;
                    padding: 30px 15px;
                }}
                .container {{
                    max-width: 480px;
                    margin: 50px auto;
                    padding: 30px;
                    background: white;
                    border-radius: 12px;
                    text-align: center;
                    box-shadow: 0 2px 12px rgba(0,0,0,0.08);
                }}
                button {{
                    background: #1677d2;
                    color: white;
                    border: none;
                    padding: 14px 24px;
                    border-radius: 6px;
                    font-size: 16px;
                    cursor: pointer;
                }}
                button:hover {{
                    background: #105da8;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h2>AutoGuard Service Appointment</h2>
                <p>Appointment ID: <strong>{safe_appointment_id}</strong></p>
                <p>Proposed date and time: <strong>{safe_datetime}</strong></p>
                <p>Please confirm that your service centre accepts this appointment.</p>

                <form method="POST"
                      action="/api/v1/appointments/actions/service-centre/{safe_token}/accept">
                    <button type="submit">Accept Appointment</button>
                </form>
            </div>
        </body>
        </html>
        """
    )


@router.post(
    "/actions/service-centre/{token}/accept",
    response_class=HTMLResponse,
)
def accept_appointment_by_service_centre(
    token: str,
    request: Request,
    db: Session = Depends(get_database),
):
    """
    Accept an owner-approved appointment using a single-use token.

    Appointment update, token consumption, and audit logging
    are committed together.
    """

    token_record = AppointmentActionTokenService.get_valid_token(
        db,
        token,
    )

    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="This appointment action link is invalid, expired, or already used.",
        )

    appointment = AppointmentRepository.get_by_id(
        db,
        token_record.appointment_id,
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    try:
        decision = ServiceCentreDecision(
            service_centre_response="accepted",
            service_centre_message=(
                "Accepted through the AutoGuard email action link."
            ),
        )

        updated_appointment = (
            AppointmentService.decide_by_service_centre(
                db,
                appointment.id,
                decision,
                commit=False,
            )
        )

        consumed = AppointmentActionTokenService.consume_token(
            db,
            token_record,
            commit=False,
        )

        if not consumed:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This appointment action link has already been used.",
            )

        audit_record = AuditLog(
            actor_type="service_centre",
            actor_id=str(appointment.service_centre_id),
            action="appointment.accepted",
            entity_type="appointment",
            entity_id=str(appointment.id),
            description=(
                "Service centre accepted the appointment through "
                "a single-use email action link."
            ),
            ip_address=(
                request.client.host
                if request.client is not None
                else None
            ),
        )

        db.add(audit_record)

        db.commit()
        db.refresh(updated_appointment)

        return HTMLResponse(
            content="""
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <title>AutoGuard - Appointment Confirmed</title>
            </head>
            <body style="font-family: Arial; text-align: center; padding: 50px;">
                <h2>Appointment Accepted Successfully</h2>
                <p>The service-centre acceptance has been recorded in AutoGuard.</p>
                <p>The appointment status is now confirmed.</p>
            </body>
            </html>
            """,
            status_code=status.HTTP_200_OK,
        )

    except HTTPException:
        db.rollback()
        raise

    except LookupError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )

    except Exception:
        db.rollback()
        raise


@router.get(
    "/{appointment_id}",
    response_model=AppointmentResponse,
)
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_database),
):
    appointment = AppointmentRepository.get_by_id(
        db,
        appointment_id,
    )

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    return appointment


@router.post(
    "/{appointment_id}/decision",
    response_model=AppointmentResponse,
)
def decide_appointment(
    appointment_id: int,
    decision: AppointmentDecision,
    db: Session = Depends(get_database),
):
    try:
        return AppointmentService.decide_appointment(
            db,
            appointment_id,
            decision,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.post(
    "/{appointment_id}/service-centre-decision",
)
def service_centre_decision(
    appointment_id: int,
    decision: ServiceCentreDecision,
    db: Session = Depends(get_database),
):
    try:
        appointment = AppointmentService.decide_by_service_centre(
            db,
            appointment_id,
            decision,
        )

        return AppointmentResponse.model_validate(appointment)

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
