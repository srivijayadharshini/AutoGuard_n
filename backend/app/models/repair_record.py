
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


class RepairRecord(Base):
    __tablename__ = "repair_records"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    appointment_id: Mapped[int] = mapped_column(
        ForeignKey("appointments.id"),
        nullable=False,
        unique=True,
        index=True
    )

    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id"),
        nullable=False,
        index=True
    )

    fault_event_id: Mapped[int] = mapped_column(
        ForeignKey("fault_events.id"),
        nullable=False,
        index=True
    )

    technician_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    technician_observations: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    repair_action: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    components_replaced: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    repair_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    repair_outcome: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
