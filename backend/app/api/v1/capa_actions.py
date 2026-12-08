from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.capa_action import (
    CAPAActionCreate,
    CAPAActionResponse,
)
from app.services.capa_action_service import CAPAActionService


router = APIRouter(
    prefix="/capa",
    tags=["Corrective and Preventive Actions"],
)


@router.post(
    "/",
    response_model=CAPAActionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_capa_action(
    capa_data: CAPAActionCreate,
    db: Session = Depends(get_database),
):
    try:
        return CAPAActionService.create_capa_action(
            db,
            capa_data,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.get(
    "/by-rca/{rca_record_id}",
    response_model=list[CAPAActionResponse],
)
def get_capa_actions_by_rca(
    rca_record_id: int,
    db: Session = Depends(get_database),
):
    try:
        return CAPAActionService.get_capa_actions_by_rca(
            db,
            rca_record_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.get(
    "/{capa_action_id}",
    response_model=CAPAActionResponse,
)
def get_capa_action(
    capa_action_id: int,
    db: Session = Depends(get_database),
):
    try:
        return CAPAActionService.get_capa_action(
            db,
            capa_action_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
