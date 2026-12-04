
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TelemetryCreate(BaseModel):
    vehicle_id: int = Field(gt=0)

    source: str = Field(
        min_length=2,
        max_length=30
    )

    engine_temperature: float | None = None

    vibration_level: float | None = None

    battery_voltage: float | None = None

    engine_rpm: float | None = None

    vehicle_speed: float | None = None

    odometer_reading: float | None = Field(
        default=None,
        ge=0
    )

    recorded_at: datetime


class TelemetryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    source: str
    engine_temperature: float | None
    vibration_level: float | None
    battery_voltage: float | None
    engine_rpm: float | None
    vehicle_speed: float | None
    odometer_reading: float | None
    recorded_at: datetime
    received_at: datetime




class TelemetryWorkflowResult(BaseModel):
    workflow_execution_id: int
    workflow_id: str
    status: str
    current_step: str
    fault_event_id: int | None = None


class TelemetryIngestionResponse(TelemetryResponse):
    orchestration_results: list[TelemetryWorkflowResult] = Field(
        default_factory=list
    )
