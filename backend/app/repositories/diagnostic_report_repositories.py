
from sqlalchemy.orm import Session

from app.models.diagnostic_report import DiagnosticReport


class DiagnosticReportRepository:

    @staticmethod
    def create(
        db: Session,
        report_data: dict
    ) -> DiagnosticReport:

        report = DiagnosticReport(**report_data)

        db.add(report)
        db.commit()
        db.refresh(report)

        return report

    @staticmethod
    def get_by_id(
        db: Session,
        report_id: int
    ) -> DiagnosticReport | None:

        return (
            db.query(DiagnosticReport)
            .filter(DiagnosticReport.id == report_id)
            .first()
        )

    @staticmethod
    def get_by_fault_event(
        db: Session,
        fault_event_id: int
    ) -> list[DiagnosticReport]:

        return (
            db.query(DiagnosticReport)
            .filter(
                DiagnosticReport.fault_event_id == fault_event_id
            )
            .order_by(DiagnosticReport.created_at.desc())
            .all()
        )

    @staticmethod
    def get_latest_by_fault_event(
        db: Session,
        fault_event_id: int
    ) -> DiagnosticReport | None:

        return (
            db.query(DiagnosticReport)
            .filter(
                DiagnosticReport.fault_event_id == fault_event_id
            )
            .order_by(DiagnosticReport.created_at.desc())
            .first()
        )
