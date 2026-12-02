
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AppointmentCreate(BaseModel):
    vehicle_id: int = Field(gt=0)

    owner_id: int = Field(gt=0)

    service_centre_id: int = Field(gt=0)

    fault_event_id: int = Field(gt=0)

    proposed_datetime: datetime

    service_notes: str | None = None


class AppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    owner_id: int
    service_centre_id: int
    fault_event_id: int
    proposed_datetime: datetime
    confirmed_datetime: datetime | None
    status: str
    owner_response: str
    owner_response_at: datetime | None
    service_notes: str | None
    created_at: datetime


class AppointmentDecision(BaseModel):
    owner_response: str = Field(
        pattern="^(accepted|rejected|reschedule_requested)$"
    )

    selected_datetime: datetime | None = None

    owner_message: str | None = Field(
        default=None,
        max_length=1000
    )
