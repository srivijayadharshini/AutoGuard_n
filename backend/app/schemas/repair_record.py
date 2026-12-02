
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RepairRecordCreate(BaseModel):
    appointment_id: int = Field(gt=0)

    vehicle_id: int = Field(gt=0)

    fault_event_id: int = Field(gt=0)

    technician_name: str | None = Field(
        default=None,
        max_length=150
    )

    technician_observations: str | None = None

    repair_action: str | None = None

    components_replaced: str | None = None

    repair_status: str = Field(
        default="pending",
        pattern="^(pending|in_progress|completed|failed)$"
    )

    repair_outcome: str | None = None


class RepairRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    appointment_id: int
    vehicle_id: int
    fault_event_id: int
    technician_name: str | None
    technician_observations: str | None
    repair_action: str | None
    components_replaced: str | None
    repair_status: str
    repair_outcome: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
