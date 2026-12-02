
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RepairFeedbackCreate(BaseModel):
    repair_record_id: int = Field(gt=0)

    actual_fault_cause: str = Field(
        min_length=5
    )

    technician_feedback: str = Field(
        min_length=5
    )

    repair_effectiveness: str = Field(
        pattern="^(effective|partially_effective|ineffective)$"
    )

    issue_resolved: bool

    recurrence_observed: bool = False

    additional_observations: str | None = None


class RepairFeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repair_record_id: int
    actual_fault_cause: str
    technician_feedback: str
    repair_effectiveness: str
    issue_resolved: bool
    recurrence_observed: bool
    additional_observations: str | None
    submitted_at: datetime
