
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkflowExecutionCreate(BaseModel):
    workflow_id: str = Field(
        min_length=2,
        max_length=100
    )

    workflow_type: str = Field(
        min_length=2,
        max_length=100
    )

    vehicle_id: int | None = Field(
        default=None,
        gt=0
    )

    trigger_event: str = Field(
        min_length=2,
        max_length=100
    )

    current_step: str = Field(
        min_length=2,
        max_length=150
    )

    idempotency_key: str | None = Field(
        default=None,
        max_length=150
    )


class WorkflowExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workflow_id: str
    workflow_type: str
    vehicle_id: int | None
    trigger_event: str
    current_step: str
    status: str
    idempotency_key: str | None
    retry_count: int
    error_details: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
