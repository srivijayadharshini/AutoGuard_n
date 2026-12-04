
from datetime import datetime, timezone
from time import perf_counter

from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent
from app.repositories.agent_execution_log_repository import (
    AgentExecutionLogRepository
)


class AgentRunner:

    @staticmethod
    def run(
        db: Session,
        agent: BaseAgent,
        workflow_execution_id: int,
        context: dict
    ) -> dict:

        execution = AgentExecutionLogRepository.create(
            db,
            {
                "workflow_execution_id": workflow_execution_id,
                "agent_name": agent.agent_name,
                "agent_role": agent.agent_role,
                "action": "Execute specialist responsibility",
                "input_summary": str(context),
                "status": "started"
            }
        )

        started_at = perf_counter()

        try:
            result = agent.execute(db, context)

            if not isinstance(result, dict):
                raise TypeError(
                    "Agent execution must return a dictionary."
                )

            if result.get("status") != "completed":
                raise ValueError(
                    "Agent returned an unsuccessful execution status."
                )

            duration_ms = round(
                (perf_counter() - started_at) * 1000
            )

            AgentExecutionLogRepository.update(
                db,
                execution,
                {
                    "decision_summary": str(
                        result.get("decision", "")
                    ),
                    "output_summary": str(
                        result.get("output", {})
                    ),
                    "status": "completed",
                    "execution_duration_ms": duration_ms,
                    "completed_at": datetime.now(timezone.utc)
                }
            )

            result["agent_execution_log_id"] = execution.id

            return result

        except Exception as exc:

            duration_ms = round(
                (perf_counter() - started_at) * 1000
            )

            try:
                AgentExecutionLogRepository.update(
                    db,
                    execution,
                    {
                        "status": "failed",
                        "execution_duration_ms": duration_ms,
                        "error_details": (
                            f"{type(exc).__name__}: {str(exc)}"
                        ),
                        "completed_at": datetime.now(timezone.utc)
                    }
                )

            except Exception:
                db.rollback()
                raise

            raise
