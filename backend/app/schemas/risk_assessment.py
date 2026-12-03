from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RiskAssessmentCreate(BaseModel):

    fault_event_id: int = Field(gt=0)

    diagnostic_report_id: int = Field(gt=0)

    risk_score: float = Field(ge=0, le=100)

    risk_category: str = Field(
        min_length=2,
        max_length=30
    )

    maintenance_priority: str = Field(
        min_length=2,
        max_length=30
    )

    immediate_service_required: bool

    assessment_explanation: str = Field(
        min_length=5
    )


class RiskAssessmentResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    fault_event_id: int

    diagnostic_report_id: int

    risk_score: float

    risk_category: str

    maintenance_priority: str

    immediate_service_required: bool

    assessment_explanation: str

    created_at: datetime