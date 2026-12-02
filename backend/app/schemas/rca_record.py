
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RCARecordCreate(BaseModel):
    repair_record_id: int = Field(gt=0)

    fault_category: str = Field(
        min_length=2,
        max_length=100
    )

    identified_root_cause: str = Field(
        min_length=5
    )

    contributing_factors: str | None = None

    analysis_method: str | None = Field(
        default=None,
        max_length=100
    )

    confidence_level: str | None = Field(
        default=None,
        pattern="^(low|medium|high)$"
    )

    manufacturing_related: bool = False


class RCARecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repair_record_id: int
    fault_category: str
    identified_root_cause: str
    contributing_factors: str | None
    analysis_method: str | None
    confidence_level: str | None
    manufacturing_related: bool
    analysis_status: str
    created_at: datetime
