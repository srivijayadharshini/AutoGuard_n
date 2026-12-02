
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AgentExecutionLogCreate(BaseModel):
    workflow_execution_id: int = Field(gt=0)

    agent_name: str = Field(
        min_length=2,
        max_length=100
    )

    agent_role: str = Field(
        min_length=2,
        max_length=150
    )

    action: str = Field(
        min_length=2,
        max_length=200
    )

    input_summary: str | None = None

    decision_summary: str | None = None

    output_summary: str | None = None

    status: str = Field(
        default="started",
        pattern="^(started|completed|failed|skipped)$"
    )

    execution_duration_ms: int | None = Field(
        default=None,
        ge=0
    )

    error_details: str | None = None


class AgentExecutionLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workflow_execution_id: int
    agent_name: str
    agent_role: str
    action: str
    input_summary: str | None
    decision_summary: str | None
    output_summary: str | None
    status: str
    execution_duration_ms: int | None
    error_details: str | None
    started_at: datetime
    completed_at: datetime | None
