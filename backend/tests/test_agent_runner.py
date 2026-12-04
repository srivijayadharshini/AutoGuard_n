
import pytest

from app.agents.base_agent import BaseAgent
from app.agents.agent_runner import AgentRunner
from app.models.agent_execution_log import AgentExecutionLog
from app.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository
)


class SuccessfulTestAgent(BaseAgent):

    agent_name = "Test Agent"
    agent_role = "Testing successful execution"

    def execute(self, db, context):
        return {
            "status": "completed",
            "decision": "Test completed successfully.",
            "output": {
                "test_result": "passed"
            }
        }


class FailingTestAgent(BaseAgent):

    agent_name = "Failing Test Agent"
    agent_role = "Testing failed execution"

    def execute(self, db, context):
        raise ValueError("Simulated agent failure.")


def create_test_workflow(db):

    return WorkflowExecutionRepository.create(
        db,
        {
            "workflow_id": "agent-runner-test",
            "workflow_type": "test",
            "trigger_event": "test_event",
            "current_step": "agent_execution"
        }
    )


def test_agent_runner_records_success(db_session):

    workflow = create_test_workflow(db_session)

    result = AgentRunner.run(
        db_session,
        SuccessfulTestAgent(),
        workflow.id,
        {"test_input": "success"}
    )

    assert result["status"] == "completed"
    assert result["output"]["test_result"] == "passed"
    assert result["agent_execution_log_id"] is not None

    log = db_session.get(
        AgentExecutionLog,
        result["agent_execution_log_id"]
    )

    assert log is not None
    assert log.agent_name == "Test Agent"
    assert log.status == "completed"
    assert log.completed_at is not None
    assert log.execution_duration_ms >= 0


def test_agent_runner_records_failure(db_session):

    workflow = create_test_workflow(db_session)

    with pytest.raises(
        ValueError,
        match="Simulated agent failure."
    ):
        AgentRunner.run(
            db_session,
            FailingTestAgent(),
            workflow.id,
            {"test_input": "failure"}
        )

    log = db_session.query(AgentExecutionLog).filter_by(
        workflow_execution_id=workflow.id
    ).one()

    assert log.agent_name == "Failing Test Agent"
    assert log.status == "failed"
    assert "Simulated agent failure." in log.error_details
    assert log.completed_at is not None
    assert log.execution_duration_ms >= 0
