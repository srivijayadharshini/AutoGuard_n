
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_database
from app.schemas.diagnostic_report import DiagnosticReportResponse
from app.services.diagnostic_service import DiagnosticService
from app.repositories.diagnostic_report_repositories import (
    DiagnosticReportRepository
)


router = APIRouter(
    prefix="/diagnostics",
    tags=["Diagnostic Management"]
)


@router.post(
    "/faults/{fault_event_id}/run",
    response_model=DiagnosticReportResponse,
    status_code=201
)
def run_fault_diagnosis(
    fault_event_id: int,
    db: Session = Depends(get_database)
):
    try:
        return DiagnosticService.diagnose_fault(
            db,
            fault_event_id
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )


@router.get(
    "/reports/{report_id}",
    response_model=DiagnosticReportResponse
)
def get_diagnostic_report(
    report_id: int,
    db: Session = Depends(get_database)
):
    report = DiagnosticReportRepository.get_by_id(
        db,
        report_id
    )

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnostic report not found."
        )

    return report


@router.get(
    "/faults/{fault_event_id}/reports",
    response_model=list[DiagnosticReportResponse]
)
def get_fault_diagnostic_reports(
    fault_event_id: int,
    db: Session = Depends(get_database)
):
    reports = DiagnosticReportRepository.get_by_fault_event(
        db,
        fault_event_id
    )

    return reports
