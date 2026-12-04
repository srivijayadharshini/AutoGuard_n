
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


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id"),
        nullable=False,
        index=True
    )

    owner_id: Mapped[int] = mapped_column(
        ForeignKey("owners.id"),
        nullable=False,
        index=True
    )

    service_centre_id: Mapped[int] = mapped_column(
        ForeignKey("service_centres.id"),
        nullable=False,
        index=True
    )

    fault_event_id: Mapped[int] = mapped_column(
        ForeignKey("fault_events.id"),
        nullable=False,
        index=True
    )

    proposed_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    confirmed_datetime: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="proposed",
        nullable=False
    )

    owner_response: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    owner_response_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


    service_centre_response: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    service_centre_response_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    service_centre_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    service_centre_proposed_datetime: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


    service_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
