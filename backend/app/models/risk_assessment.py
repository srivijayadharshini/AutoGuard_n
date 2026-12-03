
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RiskAssessment(Base):

    __tablename__ = "risk_assessments"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    fault_event_id: Mapped[int] = mapped_column(
        ForeignKey("fault_events.id"),
        nullable=False,
        index=True
    )

    diagnostic_report_id: Mapped[int] = mapped_column(
        ForeignKey("diagnostic_reports.id"),
        nullable=False,
        index=True
    )

    risk_score: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    risk_category: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    maintenance_priority: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    immediate_service_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    assessment_explanation: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
