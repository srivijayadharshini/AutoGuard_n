
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AuditLogCreate(BaseModel):
    actor_type: str = Field(
        pattern="^(user|agent|system)$"
    )

    actor_id: str | None = Field(
        default=None,
        max_length=100
    )

    action: str = Field(
        min_length=2,
        max_length=150
    )

    entity_type: str = Field(
        min_length=2,
        max_length=100
    )

    entity_id: str | None = Field(
        default=None,
        max_length=100
    )

    description: str = Field(
        min_length=2
    )

    ip_address: str | None = Field(
        default=None,
        max_length=45
    )


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_type: str
    actor_id: str | None
    action: str
    entity_type: str
    entity_id: str | None
    description: str
    ip_address: str | None
    created_at: datetime
