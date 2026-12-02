
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class VehicleOwnershipCreate(BaseModel):
    vehicle_id: int = Field(gt=0)
    owner_id: int = Field(gt=0)
    start_date: date
    transfer_reason: str | None = Field(
        default=None,
        max_length=255
    )


class VehicleOwnershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    owner_id: int
    start_date: date
    end_date: date | None
    transfer_reason: str | None
    created_at: datetime



class VehicleOwnershipTransfer(BaseModel):
    new_owner_id: int = Field(gt=0)
    transfer_date: date
    transfer_reason: str | None = Field(
        default=None,
        max_length=255
    )

