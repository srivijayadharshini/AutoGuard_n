
from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """
    Common contract for all AutoGuard specialist agents.
    """

    agent_name: str
    agent_role: str

    @abstractmethod
    def execute(
        self,
        db: Any,
        context: dict
    ) -> dict:
        """
        Execute the agent's assigned responsibility.

        Returns a structured result containing:
        - status
        - decision
        - output
        """
        raise NotImplementedError(
            "Specialist agents must implement execute()."
        )
