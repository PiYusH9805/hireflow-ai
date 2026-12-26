
"""
HireFlow AI - Action Executor

Validates recruitment actions and checks approval
requirements before allowing execution.
"""

from typing import Any, Callable

from pydantic import ValidationError

from hireflow.schemas.agent_action import AgentActionRequest
from hireflow.services.action_policy import (
    ActionPolicyError,
    get_action_policy,
)


class ActionExecutionError(Exception):
    """Raised when an action cannot be executed."""


class ActionExecutor:
    """Validates and controls recruitment action execution."""

    def __init__(self) -> None:
        self._handlers: dict[str, Callable] = {}

    def register_handler(
        self,
        action: str,
        handler: Callable,
    ) -> None:
        """Register a handler for an approved action type."""

        if not isinstance(action, str) or not action.strip():
            raise ActionExecutionError(
                "Action name must be a non-empty string."
            )

        if not callable(handler):
            raise ActionExecutionError(
                "Action handler must be callable."
            )

        normalized = action.strip().lower()

        if normalized in self._handlers:
            raise ActionExecutionError(
                f"Handler already registered for '{normalized}'."
            )

        self._handlers[normalized] = handler

    async def execute(
        self,
        request: AgentActionRequest,
        *,
        approval_granted: bool = False,
    ) -> dict[str, Any]:
        """
        Validate the request and execute its registered handler.

        Approval must be supplied by a trusted server-side
        workflow, never directly from an untrusted AI prompt.
        """

        try:
            validated = AgentActionRequest.model_validate(
                request.model_dump()
                if isinstance(request, AgentActionRequest)
                else request
            )
        except (ValidationError, TypeError, ValueError) as error:
            raise ActionExecutionError(
                "Invalid agent action request."
            ) from error

        try:
            policy = get_action_policy(validated.action)
        except ActionPolicyError as error:
            raise ActionExecutionError(
                "Action does not have a valid execution policy."
            ) from error

        if (
            policy.approval_required
            and approval_granted is not True
        ):
            raise ActionExecutionError(
                "Recruiter approval is required before execution."
            )

        handler = self._handlers.get(validated.action)

        if handler is None:
            raise ActionExecutionError(
                f"No handler registered for '{validated.action}'."
            )

        try:
            result = handler(validated)

            if hasattr(result, "__await__"):
                result = await result

            if not isinstance(result, dict):
                raise ActionExecutionError(
                    "Action handler must return a dictionary."
                )

            return result

        except ActionExecutionError:
            raise

        except Exception as error:
            raise ActionExecutionError(
                f"Execution failed for '{validated.action}'."
            ) from error

    def list_registered_actions(self) -> list[str]:
        """Return registered action names."""

        return sorted(self._handlers.keys())


action_executor = ActionExecutor()
