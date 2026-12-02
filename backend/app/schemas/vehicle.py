
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class VehicleCreate(BaseModel):
    registration_number: str = Field(
        min_length=3,
        max_length=30
    )

    vin: str = Field(
        min_length=5,
        max_length=50
    )

    manufacturer: str = Field(
        min_length=2,
        max_length=100
    )

    model_name: str = Field(
        min_length=1,
        max_length=100
    )

    manufacturing_year: int = Field(
        ge=1886,
        le=2100
    )

    fuel_type: str = Field(
        min_length=2,
        max_length=30
    )


class VehicleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    registration_number: str
    vin: str
    manufacturer: str
    model_name: str
    manufacturing_year: int
    fuel_type: str
    created_at: datetime
