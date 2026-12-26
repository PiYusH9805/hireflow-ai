
"""
HireFlow AI - Agent Registry

Maintains a central registry of available recruitment agents.
"""

from typing import Any, Callable


class AgentRegistryError(Exception):
    """Raised when an agent registration or lookup fails."""


class AgentRegistry:
    """Central registry for HireFlow AI agents."""

    def __init__(self) -> None:
        self._agents: dict[str, Any] = {}

    def register(
        self,
        name: str,
        agent: Any,
        *,
        replace: bool = False,
    ) -> None:
        """Register an agent using a unique name."""

        normalized_name = self._normalize_name(name)

        if agent is None:
            raise AgentRegistryError(
                "Cannot register an empty agent."
            )

        if (
            normalized_name in self._agents
            and not replace
        ):
            raise AgentRegistryError(
                f"Agent '{normalized_name}' is already registered."
            )

        self._agents[normalized_name] = agent

    def get(self, name: str) -> Any:
        """Return a registered agent."""

        normalized_name = self._normalize_name(name)

        if normalized_name not in self._agents:
            raise AgentRegistryError(
                f"Agent '{normalized_name}' is not registered."
            )

        return self._agents[normalized_name]

    def has(self, name: str) -> bool:
        """Check whether an agent is registered."""

        normalized_name = self._normalize_name(name)

        return normalized_name in self._agents

    def list_agents(self) -> list[str]:
        """Return all registered agent names."""

        return sorted(self._agents.keys())

    def unregister(self, name: str) -> None:
        """Remove a registered agent."""

        normalized_name = self._normalize_name(name)

        if normalized_name not in self._agents:
            raise AgentRegistryError(
                f"Agent '{normalized_name}' is not registered."
            )

        del self._agents[normalized_name]

    @staticmethod
    def _normalize_name(name: str) -> str:
        """Normalize and validate agent names."""

        if not isinstance(name, str) or not name.strip():
            raise AgentRegistryError(
                "Agent name must be a non-empty string."
            )

        return name.strip().lower()


# Shared registry instance for the application.
agent_registry = AgentRegistry()
