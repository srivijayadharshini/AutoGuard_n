
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.telemetry import (
    TelemetryCreate,
    TelemetryResponse,
    TelemetryIngestionResponse
)
from app.services.telemetry_service import TelemetryService


router = APIRouter(
    prefix="/telemetry",
    tags=["Telemetry"]
)


@router.post(
    "/",
    response_model=TelemetryIngestionResponse,
    status_code=status.HTTP_201_CREATED
)
def record_telemetry(
    telemetry_data: TelemetryCreate,
    db: Session = Depends(get_database)
):
    try:
        return TelemetryService.record_telemetry(db, telemetry_data)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc)
        )


@router.get("/{telemetry_id}", response_model=TelemetryResponse)
def get_telemetry(
    telemetry_id: int,
    db: Session = Depends(get_database)
):
    try:
        return TelemetryService.get_telemetry(db, telemetry_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )


@router.get(
    "/vehicle/{vehicle_id}/history",
    response_model=list[TelemetryResponse]
)
def get_vehicle_history(
    vehicle_id: int,
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_database)
):
    try:
        return TelemetryService.get_vehicle_history(db, vehicle_id, limit)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )


@router.get(
    "/vehicle/{vehicle_id}/latest",
    response_model=TelemetryResponse | None
)
def get_latest_telemetry(
    vehicle_id: int,
    db: Session = Depends(get_database)
):
    try:
        return TelemetryService.get_latest_telemetry(db, vehicle_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )
