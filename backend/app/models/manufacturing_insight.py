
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


class ManufacturingInsight(Base):
    __tablename__ = "manufacturing_insights"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    rca_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("rca_records.id"),
        nullable=True,
        index=True
    )

    capa_action_id: Mapped[int | None] = mapped_column(
        ForeignKey("capa_actions.id"),
        nullable=True
    )

    component_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    insight_category: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    insight_title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    insight_description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    affected_vehicle_count: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    severity: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    recommended_manufacturing_action: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending_review",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
