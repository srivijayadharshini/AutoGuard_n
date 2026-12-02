
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.services.vehicle_context_service import (
    VehicleContextService
)


router = APIRouter(
    prefix="/vehicle-context",
    tags=["Vehicle Context"]
)


@router.get("/{vehicle_id}")
def get_vehicle_context(
    vehicle_id: int,
    db: Session = Depends(get_database)
):
    try:
        context = VehicleContextService.get_vehicle_context(
            db,
            vehicle_id
        )

        return {
            "vehicle": {
                "id": context["vehicle"].id,
                "registration_number": context["vehicle"].registration_number,
                "vin": context["vehicle"].vin,
                "manufacturer": context["vehicle"].manufacturer,
                "model_name": context["vehicle"].model_name,
                "manufacturing_year": context["vehicle"].manufacturing_year,
                "fuel_type": context["vehicle"].fuel_type
            },
            "current_owner": {
                "id": context["owner"].id,
                "full_name": context["owner"].full_name,
                "email": context["owner"].email,
                "phone": context["owner"].phone
            },
            "ownership": {
                "id": context["ownership"].id,
                "start_date": context["ownership"].start_date,
                "end_date": context["ownership"].end_date
            }
        }

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )
