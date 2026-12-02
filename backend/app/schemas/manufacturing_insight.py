
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ManufacturingInsightCreate(BaseModel):
    rca_record_id: int | None = Field(
        default=None,
        gt=0
    )

    capa_action_id: int | None = Field(
        default=None,
        gt=0
    )

    component_name: str = Field(
        min_length=2,
        max_length=150
    )

    insight_category: str = Field(
        min_length=2,
        max_length=100
    )

    insight_title: str = Field(
        min_length=2,
        max_length=200
    )

    insight_description: str = Field(
        min_length=5
    )

    affected_vehicle_count: int = Field(
        default=1,
        ge=1
    )

    severity: str = Field(
        pattern="^(low|medium|high|critical)$"
    )

    recommended_manufacturing_action: str = Field(
        min_length=5
    )


class ManufacturingInsightResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rca_record_id: int | None
    capa_action_id: int | None
    component_name: str
    insight_category: str
    insight_title: str
    insight_description: str
    affected_vehicle_count: int
    severity: str
    recommended_manufacturing_action: str
    status: str
    created_at: datetime
