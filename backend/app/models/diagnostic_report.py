
from datetime import datetime

from sqlalchemy import (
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


class DiagnosticReport(Base):
    __tablename__ = "diagnostic_reports"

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

    probable_cause: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    diagnosis_details: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    recommended_action: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    urgency_level: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    confidence_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    estimated_rul_days: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    model_version: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
