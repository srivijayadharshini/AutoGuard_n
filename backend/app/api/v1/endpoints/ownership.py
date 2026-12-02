
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.vehicle_ownership import (
    VehicleOwnershipCreate,
    VehicleOwnershipResponse,
    VehicleOwnershipTransfer
)
from app.services.vehicle_ownership_service import (
    VehicleOwnershipService
)


router = APIRouter(
    prefix="/ownership",
    tags=["Vehicle Ownership"]
)


@router.post(
    "/",
    response_model=VehicleOwnershipResponse,
    status_code=status.HTTP_201_CREATED
)
def register_initial_owner(
    ownership_data: VehicleOwnershipCreate,
    db: Session = Depends(get_database)
):
    try:
        return VehicleOwnershipService.register_initial_owner(
            db,
            ownership_data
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


@router.get(
    "/vehicles/{vehicle_id}/current",
    response_model=VehicleOwnershipResponse
)
def get_current_owner(
    vehicle_id: int,
    db: Session = Depends(get_database)
):
    try:
        return VehicleOwnershipService.get_current_owner(
            db,
            vehicle_id
        )
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


@router.get(
    "/vehicles/{vehicle_id}/history",
    response_model=list[VehicleOwnershipResponse]
)
def get_ownership_history(
    vehicle_id: int,
    db: Session = Depends(get_database)
):
    try:
        return VehicleOwnershipService.get_ownership_history(
            db,
            vehicle_id
        )
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


@router.post(
    "/vehicles/{vehicle_id}/transfer",
    response_model=VehicleOwnershipResponse
)
def transfer_vehicle_ownership(
    vehicle_id: int,
    transfer_data: VehicleOwnershipTransfer,
    db: Session = Depends(get_database)
):
    try:
        return VehicleOwnershipService.transfer_ownership(
            db=db,
            vehicle_id=vehicle_id,
            new_owner_id=transfer_data.new_owner_id,
            transfer_date=transfer_data.transfer_date,
            transfer_reason=transfer_data.transfer_reason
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
