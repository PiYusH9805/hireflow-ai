
"""
HireFlow AI - Agent Orchestrator

Coordinates registered agents and executes their tasks.
"""

import inspect
from typing import Any

from hireflow.services.agent_registry import (
    AgentRegistry,
    AgentRegistryError,
)


class AgentOrchestrationError(Exception):
    """Raised when agent orchestration fails."""


class AgentOrchestrator:
    """
    Routes tasks to registered agents.

    Supported agent interfaces:
    - ainvoke(payload)
    - invoke(payload)
    - async callable(payload)
    - callable(payload)
    """

    def __init__(
        self,
        registry: AgentRegistry | None = None,
    ) -> None:
        self.registry = registry or AgentRegistry()

    async def execute(
        self,
        agent_name: str,
        payload: dict[str, Any],
    ) -> Any:
        """
        Execute a task using the selected agent.

        Args:
            agent_name: Registered agent name.
            payload: Input data for the agent.

        Returns:
            Agent execution result.
        """

        if not isinstance(payload, dict):
            raise AgentOrchestrationError(
                "Agent payload must be a dictionary."
            )

        try:
            agent = self.registry.get(agent_name)
        except AgentRegistryError as error:
            raise AgentOrchestrationError(
                str(error)
            ) from error

        try:
            if hasattr(agent, "ainvoke"):
                result = agent.ainvoke(payload)

            elif hasattr(agent, "invoke"):
                result = agent.invoke(payload)

            elif callable(agent):
                result = agent(payload)

            else:
                raise AgentOrchestrationError(
                    f"Agent '{agent_name}' has no supported execution method."
                )

            if inspect.isawaitable(result):
                result = await result

            return result

        except AgentOrchestrationError:
            raise

        except Exception as error:
            raise AgentOrchestrationError(
                f"Agent '{agent_name}' execution failed."
            ) from error

    def list_available_agents(self) -> list[str]:
        """Return registered agent names."""

        return self.registry.list_agents()


# Shared orchestrator instance.
agent_orchestrator = AgentOrchestrator()
