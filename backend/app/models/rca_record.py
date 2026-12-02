
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RCARecord(Base):
    __tablename__ = "rca_records"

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

    fault_category: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    identified_root_cause: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    contributing_factors: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    analysis_method: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    confidence_level: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    manufacturing_related: Mapped[bool] = mapped_column(
        default=False,
        nullable=False
    )

    analysis_status: Mapped[str] = mapped_column(
        String(30),
        default="pending_review",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
