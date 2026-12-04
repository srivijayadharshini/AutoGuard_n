
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.repositories.service_centre_repository import (
    ServiceCentreRepository
)
from app.schemas.service_centre import (
    ServiceCentreCreate,
    ServiceCentreResponse
)


router = APIRouter(
    prefix="/service-centres",
    tags=["Service Centres"]
)


@router.post(
    "/",
    response_model=ServiceCentreResponse,
    status_code=status.HTTP_201_CREATED
)
def create_service_centre(
    centre_data: ServiceCentreCreate,
    db: Session = Depends(get_database)
):

    try:
        data = centre_data.model_dump()

        return ServiceCentreRepository.create(
            db,
            data
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to register service centre."
        )


@router.get(
    "/",
    response_model=list[ServiceCentreResponse]
)
def get_service_centres(
    active_only: bool = False,
    db: Session = Depends(get_database)
):

    return ServiceCentreRepository.get_all(
        db,
        active_only
    )


@router.get(
    "/{centre_id}",
    response_model=ServiceCentreResponse
)
def get_service_centre(
    centre_id: int,
    db: Session = Depends(get_database)
):

    centre = ServiceCentreRepository.get_by_id(
        db,
        centre_id
    )

    if centre is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service centre not found."
        )

    return centre
