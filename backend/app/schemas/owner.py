
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OwnerCreate(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=120
    )

    email: EmailStr

    phone: str | None = Field(
        default=None,
        max_length=30
    )


class OwnerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    phone: str | None
    is_active: bool
    created_at: datetime
