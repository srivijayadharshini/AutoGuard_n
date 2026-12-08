from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.repair_feedback import (
    RepairFeedbackCreate,
    RepairFeedbackResponse,
)
from app.services.repair_feedback_service import RepairFeedbackService


router = APIRouter(
    prefix="/feedback",
    tags=["Repair Feedback"],
)


@router.post(
    "/",
    response_model=RepairFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_repair_feedback(
    feedback_data: RepairFeedbackCreate,
    db: Session = Depends(get_database),
):
    try:
        return RepairFeedbackService.submit_feedback(
            db,
            feedback_data,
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
    response_model=RepairFeedbackResponse,
)
def get_feedback_by_repair_record(
    repair_record_id: int,
    db: Session = Depends(get_database),
):
    try:
        feedback = RepairFeedbackService.get_feedback_by_repair_record(
            db,
            repair_record_id,
        )

        if feedback is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No feedback found for this repair record.",
            )

        return feedback

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )


@router.get(
    "/{feedback_id}",
    response_model=RepairFeedbackResponse,
)
def get_repair_feedback(
    feedback_id: int,
    db: Session = Depends(get_database),
):
    try:
        return RepairFeedbackService.get_feedback(
            db,
            feedback_id,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
