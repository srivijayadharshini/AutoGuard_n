from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.manufacturing_insight import (
    ManufacturingInsightCreate,
    ManufacturingInsightResponse,
)
from app.services.manufacturing_insight_service import (
    ManufacturingInsightService,
)


router = APIRouter(
    prefix="/manufacturing-insights",
    tags=["Manufacturing Quality Insights"],
)


@router.post(
    "/",
    response_model=ManufacturingInsightResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_manufacturing_insight(
    insight_data: ManufacturingInsightCreate,
    db: Session = Depends(get_database),
):
    try:
        return ManufacturingInsightService.create_insight(
            db,
            insight_data,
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
    "/by-rca/{rca_record_id}",
    response_model=list[ManufacturingInsightResponse],
)
def get_insights_by_rca(
    rca_record_id: int,
    db: Session = Depends(get_database),
):
    try:
        return ManufacturingInsightService.get_insights_by_rca(
            db,
            rca_record_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.get(
    "/by-capa/{capa_action_id}",
    response_model=list[ManufacturingInsightResponse],
)
def get_insights_by_capa(
    capa_action_id: int,
    db: Session = Depends(get_database),
):
    try:
        return ManufacturingInsightService.get_insights_by_capa(
            db,
            capa_action_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.get(
    "/{insight_id}",
    response_model=ManufacturingInsightResponse,
)
def get_manufacturing_insight(
    insight_id: int,
    db: Session = Depends(get_database),
):
    try:
        return ManufacturingInsightService.get_insight(
            db,
            insight_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
