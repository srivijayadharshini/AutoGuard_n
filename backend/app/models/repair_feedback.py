
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RepairFeedback(Base):
    __tablename__ = "repair_feedback"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    repair_record_id: Mapped[int] = mapped_column(
        ForeignKey("repair_records.id"),
        nullable=False,
        index=True
    )

    actual_fault_cause: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    technician_feedback: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    repair_effectiveness: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    issue_resolved: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    recurrence_observed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    additional_observations: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
