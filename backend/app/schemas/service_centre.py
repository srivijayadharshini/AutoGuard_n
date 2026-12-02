
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ServiceCentreCreate(BaseModel):
    centre_name: str = Field(
        min_length=2,
        max_length=150
    )

    email: EmailStr

    phone: str | None = Field(
        default=None,
        max_length=30
    )

    address: str = Field(
        min_length=5,
        max_length=500
    )

    city: str = Field(
        min_length=2,
        max_length=100
    )

    state: str = Field(
        min_length=2,
        max_length=100
    )


class ServiceCentreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    centre_name: str
    email: EmailStr
    phone: str | None
    address: str
    city: str
    state: str
    is_active: bool
    created_at: datetime
