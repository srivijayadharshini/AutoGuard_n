from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.rca_record import (
    RCARecordCreate,
    RCARecordResponse,
)
from app.services.rca_record_service import RCARecordService


router = APIRouter(
    prefix="/rca",
    tags=["Root Cause Analysis"],
)


@router.post(
    "/",
    response_model=RCARecordResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_rca_record(
    rca_data: RCARecordCreate,
    db: Session = Depends(get_database),
):
    try:
        return RCARecordService.create_rca_record(
            db,
            rca_data,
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
    "/by-repair/{repair_record_id}",
    response_model=RCARecordResponse,
)
def get_rca_by_repair_record(
    repair_record_id: int,
    db: Session = Depends(get_database),
):
    try:
        rca_record = RCARecordService.get_rca_by_repair_record(
            db,
            repair_record_id,
        )

        if rca_record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No RCA record found for this repair.",
            )

        return rca_record

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.get(
    "/{rca_record_id}",
    response_model=RCARecordResponse,
)
def get_rca_record(
    rca_record_id: int,
    db: Session = Depends(get_database),
):
    try:
        return RCARecordService.get_rca_record(
            db,
            rca_record_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
