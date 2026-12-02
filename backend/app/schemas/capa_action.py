
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CAPAActionCreate(BaseModel):
    rca_record_id: int = Field(gt=0)

    action_type: str = Field(
        pattern="^(corrective|preventive)$"
    )

    action_description: str = Field(
        min_length=5
    )

    responsible_department: str | None = Field(
        default=None,
        max_length=100
    )

    responsible_person: str | None = Field(
        default=None,
        max_length=150
    )

    priority: str = Field(
        default="medium",
        pattern="^(low|medium|high|critical)$"
    )

    due_date: datetime | None = None


class CAPAActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rca_record_id: int
    action_type: str
    action_description: str
    responsible_department: str | None
    responsible_person: str | None
    priority: str
    status: str
    due_date: datetime | None
    completed_at: datetime | None
    effectiveness_notes: str | None
    created_at: datetime
