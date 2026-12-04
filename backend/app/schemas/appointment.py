
from datetime import datetime, timezone

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)


class AppointmentCreate(BaseModel):

    vehicle_id: int = Field(gt=0)

    service_centre_id: int = Field(gt=0)

    fault_event_id: int = Field(gt=0)

    proposed_datetime: datetime

    service_notes: str | None = Field(
        default=None,
        max_length=2000
    )

    @field_validator("proposed_datetime")
    @classmethod
    def validate_proposed_datetime(cls, value):

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Appointment datetime must include a timezone."
            )

        if value <= datetime.now(timezone.utc):
            raise ValueError(
                "Appointment datetime must be in the future."
            )

        return value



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

    service_centre_response: str
    service_centre_response_at: datetime | None
    service_centre_message: str | None
    service_centre_proposed_datetime: datetime | None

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

    @model_validator(mode="after")
    def validate_decision(self):

        if self.owner_response == "reschedule_requested":

            if self.selected_datetime is None:
                raise ValueError(
                    "A new appointment datetime is required "
                    "when requesting rescheduling."
                )

            if (
                self.selected_datetime.tzinfo is None
                or self.selected_datetime.utcoffset() is None
            ):
                raise ValueError(
                    "Selected datetime must include a timezone."
                )

            if self.selected_datetime <= datetime.now(timezone.utc):
                raise ValueError(
                    "Selected appointment datetime must be in the future."
                )

        elif self.selected_datetime is not None:
            raise ValueError(
                "Selected datetime is only allowed "
                "when requesting rescheduling."
            )

        return self



class ServiceCentreDecision(BaseModel):

    service_centre_response: str = Field(
        pattern="^(accepted|rejected|reschedule_requested)$"
    )

    selected_datetime: datetime | None = None

    service_centre_message: str | None = Field(
        default=None,
        max_length=2000
    )

    @model_validator(mode="after")
    def validate_service_centre_decision(self):

        if self.service_centre_response == "reschedule_requested":

            if self.selected_datetime is None:
                raise ValueError(
                    "An alternative appointment datetime is required."
                )

            if (
                self.selected_datetime.tzinfo is None
                or self.selected_datetime.utcoffset() is None
            ):
                raise ValueError(
                    "Selected datetime must include a timezone."
                )

            if self.selected_datetime <= datetime.now(timezone.utc):
                raise ValueError(
                    "Alternative appointment datetime must be in the future."
                )

        elif self.selected_datetime is not None:
            raise ValueError(
                "Alternative datetime is only allowed "
                "when requesting rescheduling."
            )

        if (
            self.service_centre_response == "rejected"
            and not self.service_centre_message
        ):
            raise ValueError(
                "A rejection reason must be provided."
            )

        return self
