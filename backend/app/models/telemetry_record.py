
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TelemetryRecord(Base):
    __tablename__ = "telemetry_records"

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

    source: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    engine_temperature: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    vibration_level: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    battery_voltage: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    engine_rpm: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    vehicle_speed: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    odometer_reading: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
