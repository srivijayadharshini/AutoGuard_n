
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DiagnosticReportCreate(BaseModel):
    fault_event_id: int = Field(gt=0)

    probable_cause: str = Field(
        min_length=5
    )

    diagnosis_details: str = Field(
        min_length=5
    )

    recommended_action: str = Field(
        min_length=5
    )

    urgency_level: str = Field(
        min_length=2,
        max_length=30
    )

    confidence_score: float | None = Field(
        default=None,
        ge=0,
        le=1
    )

    estimated_rul_days: float | None = Field(
        default=None,
        ge=0
    )

    model_version: str | None = Field(
        default=None,
        max_length=100
    )


class DiagnosticReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fault_event_id: int
    probable_cause: str
    diagnosis_details: str
    recommended_action: str
    urgency_level: str
    confidence_score: float | None
    estimated_rul_days: float | None
    model_version: str | None
    created_at: datetime
