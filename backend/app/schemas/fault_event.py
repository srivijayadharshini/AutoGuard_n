
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FaultEventCreate(BaseModel):
    vehicle_id: int = Field(gt=0)

    telemetry_record_id: int | None = Field(
        default=None,
        gt=0
    )

    fault_code: str = Field(
        min_length=2,
        max_length=50
    )

    fault_title: str = Field(
        min_length=2,
        max_length=150
    )

    description: str = Field(
        min_length=5
    )

    severity: str = Field(
        min_length=2,
        max_length=30
    )

    risk_score: float | None = Field(
        default=None,
        ge=0,
        le=100
    )


class FaultEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    telemetry_record_id: int | None

    fault_code: str
    fault_title: str
    description: str
    severity: str
    risk_score: float | None

    status: str
    occurrence_count: int
    detected_at: datetime
    last_seen_at: datetime | None
    resolved_at: datetime | None

