
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent_execution_log import AgentExecutionLog


class AgentExecutionLogRepository:

    @staticmethod
    def create(
        db: Session,
        execution_data: dict
    ) -> AgentExecutionLog:

        execution = AgentExecutionLog(**execution_data)

        try:
            db.add(execution)
            db.commit()
            db.refresh(execution)
            return execution

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_id(
        db: Session,
        execution_id: int
    ) -> AgentExecutionLog | None:

        statement = select(AgentExecutionLog).where(
            AgentExecutionLog.id == execution_id
        )

        return db.scalar(statement)

    @staticmethod
    def update(
        db: Session,
        execution: AgentExecutionLog,
        update_data: dict
    ) -> AgentExecutionLog:

        allowed_fields = {
            "decision_summary",
            "output_summary",
            "status",
            "execution_duration_ms",
            "error_details",
            "completed_at"
        }

        invalid_fields = set(update_data) - allowed_fields

        if invalid_fields:
            raise ValueError(
                f"Unsupported agent execution fields: "
                f"{sorted(invalid_fields)}"
            )

        if "status" in update_data and update_data["status"] not in (
            "started",
            "completed",
            "failed",
            "skipped"
        ):
            raise ValueError("Invalid agent execution status.")

        if (
            "execution_duration_ms" in update_data
            and update_data["execution_duration_ms"] is not None
            and update_data["execution_duration_ms"] < 0
        ):
            raise ValueError(
                "Execution duration cannot be negative."
            )

        try:
            for field, value in update_data.items():
                setattr(execution, field, value)

            db.commit()
            db.refresh(execution)

            return execution

        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_by_workflow(
        db: Session,
        workflow_execution_id: int
    ) -> list[AgentExecutionLog]:

        statement = (
            select(AgentExecutionLog)
            .where(
                AgentExecutionLog.workflow_execution_id
                == workflow_execution_id
            )
            .order_by(
                AgentExecutionLog.started_at.asc(),
                AgentExecutionLog.id.asc()
            )
        )

        return list(db.scalars(statement).all())
