
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.owner import OwnerCreate, OwnerResponse
from app.services.owner_service import OwnerService


router = APIRouter(
    prefix="/owners",
    tags=["Owners"]
)


@router.post(
    "/",
    response_model=OwnerResponse,
    status_code=status.HTTP_201_CREATED
)
def register_owner(
    owner_data: OwnerCreate,
    db: Session = Depends(get_database)
):
    try:
        return OwnerService.register_owner(db, owner_data)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


@router.get(
    "/",
    response_model=list[OwnerResponse]
)
def get_all_owners(
    db: Session = Depends(get_database)
):
    return OwnerService.get_all_owners(db)


@router.get(
    "/{owner_id}",
    response_model=OwnerResponse
)
def get_owner(
    owner_id: int,
    db: Session = Depends(get_database)
):
    try:
        return OwnerService.get_owner(db, owner_id)

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )
