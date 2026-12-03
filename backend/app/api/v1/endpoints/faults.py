
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.fault_event import FaultEventResponse
from app.services.fault_service import FaultService


router = APIRouter(
    prefix="/faults",
    tags=["Fault Management"]
)


@router.get(
    "/{fault_id}",
    response_model=FaultEventResponse
)
def get_fault(
    fault_id: int,
    db: Session = Depends(get_database)
):
    try:
        return FaultService.get_fault(db, fault_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )


@router.get(
    "/vehicle/{vehicle_id}/history",
    response_model=list[FaultEventResponse]
)
def get_vehicle_fault_history(
    vehicle_id: int,
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_database)
):
    try:
        return FaultService.get_vehicle_history(
            db,
            vehicle_id,
            limit
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )


@router.get(
    "/vehicle/{vehicle_id}/active",
    response_model=list[FaultEventResponse]
)
def get_active_vehicle_faults(
    vehicle_id: int,
    db: Session = Depends(get_database)
):
    try:
        return FaultService.get_active_faults(
            db,
            vehicle_id
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )
