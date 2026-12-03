
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_database

from app.schemas.risk_assessment import (
    RiskAssessmentResponse
)

from app.services.risk_assessment_service import (
    RiskAssessmentService
)

from app.repositories.risk_assessment_repository import (
    RiskAssessmentRepository
)


router = APIRouter(
    prefix="/risk-assessments",
    tags=["Risk Assessment"]
)


@router.post(
    "/faults/{fault_event_id}/run",
    response_model=RiskAssessmentResponse,
    status_code=201
)
def run_risk_assessment(
    fault_event_id: int,
    diagnostic_report_id: int,
    db: Session = Depends(get_database)
):
    try:
        return RiskAssessmentService.assess_fault(
            db,
            fault_event_id,
            diagnostic_report_id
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
    "/{assessment_id}",
    response_model=RiskAssessmentResponse
)
def get_risk_assessment(
    assessment_id: int,
    db: Session = Depends(get_database)
):
    assessment = RiskAssessmentRepository.get_by_id(
        db,
        assessment_id
    )

    if assessment is None:
        raise HTTPException(
            status_code=404,
            detail="Risk assessment not found."
        )

    return assessment


@router.get(
    "/faults/{fault_event_id}/history",
    response_model=list[RiskAssessmentResponse]
)
def get_fault_risk_history(
    fault_event_id: int,
    db: Session = Depends(get_database)
):
    try:
        return RiskAssessmentService.get_fault_history(
            db,
            fault_event_id
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )
