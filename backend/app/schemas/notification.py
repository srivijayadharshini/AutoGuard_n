
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class NotificationCreate(BaseModel):
    vehicle_id: int = Field(gt=0)

    owner_id: int | None = Field(
        default=None,
        gt=0
    )

    appointment_id: int | None = Field(
        default=None,
        gt=0
    )

    fault_event_id: int | None = Field(
        default=None,
        gt=0
    )

    recipient_type: str = Field(
        pattern="^(owner|service_centre)$"
    )

    recipient_email: EmailStr

    notification_type: str = Field(
        min_length=2,
        max_length=50
    )

    subject: str = Field(
        min_length=2,
        max_length=255
    )

    message: str = Field(
        min_length=2
    )


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    owner_id: int | None
    appointment_id: int | None
    fault_event_id: int | None
    recipient_type: str
    recipient_email: EmailStr
    notification_type: str
    subject: str
    message: str
    status: str
    sent_at: datetime | None
    error_message: str | None
    created_at: datetime
