from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.repair_record import (
    RepairRecordCreate,
    RepairRecordResponse,
)
from app.services.repair_record_service import RepairRecordService


router = APIRouter(
    prefix="/repairs",
    tags=["Repairs"],
)


@router.post(
    "/",
    response_model=RepairRecordResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_repair_record(
    repair_data: RepairRecordCreate,
    db: Session = Depends(get_database),
):
    try:
        return RepairRecordService.create_repair_record(
            db,
            repair_data,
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


@router.get(
    "/by-appointment/{appointment_id}",
    response_model=RepairRecordResponse,
)
def get_repair_record_by_appointment(
    appointment_id: int,
    db: Session = Depends(get_database),
):
    repair_record = RepairRecordService.get_repair_record_by_appointment(
        db,
        appointment_id,
    )

    if repair_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No repair record found for this appointment.",
        )

    return repair_record


@router.get(
    "/by-vehicle/{vehicle_id}",
    response_model=list[RepairRecordResponse],
)
def get_repair_records_by_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_database),
):
    try:
        return RepairRecordService.get_repair_records_by_vehicle(
            db,
            vehicle_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.get(
    "/{repair_record_id}",
    response_model=RepairRecordResponse,
)
def get_repair_record(
    repair_record_id: int,
    db: Session = Depends(get_database),
):
    try:
        return RepairRecordService.get_repair_record(
            db,
            repair_record_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
