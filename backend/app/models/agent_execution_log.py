
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    workflow_execution_id: Mapped[int] = mapped_column(
        ForeignKey("workflow_executions.id"),
        nullable=False,
        index=True
    )

    agent_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )

    agent_role: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    action: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    input_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    decision_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    output_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="started",
        nullable=False
    )

    execution_duration_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    error_details: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
