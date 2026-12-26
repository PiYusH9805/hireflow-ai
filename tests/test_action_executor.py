
import unittest

from hireflow.schemas.agent_action import AgentActionRequest
from hireflow.services.action_executor import (
    ActionExecutor,
    ActionExecutionError,
)


class TestActionExecutor(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.executor = ActionExecutor()

    async def test_register_and_execute_safe_action(self):
        self.executor.register_handler(
            "list_jobs",
            lambda request: {"jobs": []},
        )

        result = await self.executor.execute(
            AgentActionRequest(action="list_jobs")
        )

        self.assertEqual(result, {"jobs": []})

    async def test_sensitive_action_requires_approval(self):
        self.executor.register_handler(
            "send_email",
            lambda request: {"sent": True},
        )

        with self.assertRaises(ActionExecutionError):
            await self.executor.execute(
                AgentActionRequest(action="send_email")
            )

    async def test_sensitive_action_with_approval(self):
        self.executor.register_handler(
            "send_email",
            lambda request: {"sent": True},
        )

        result = await self.executor.execute(
            AgentActionRequest(action="send_email"),
            approval_granted=True,
        )

        self.assertTrue(result["sent"])

    async def test_unregistered_handler_rejected(self):
        with self.assertRaises(ActionExecutionError):
            await self.executor.execute(
                AgentActionRequest(action="list_jobs")
            )

    async def test_duplicate_handler_rejected(self):
        handler = lambda request: {}

        self.executor.register_handler("list_jobs", handler)

        with self.assertRaises(ActionExecutionError):
            self.executor.register_handler("list_jobs", handler)

    async def test_invalid_handler_rejected(self):
        with self.assertRaises(ActionExecutionError):
            self.executor.register_handler("list_jobs", None)

    async def test_async_handler_supported(self):

        async def handler(request):
            return {"status": "completed"}

        self.executor.register_handler("list_jobs", handler)

        result = await self.executor.execute(
            AgentActionRequest(action="list_jobs")
        )

        self.assertEqual(
            result["status"],
            "completed",
        )

    async def test_handler_failure_is_safely_wrapped(self):

        def handler(request):
            raise RuntimeError("Sensitive internal details")

        self.executor.register_handler("list_jobs", handler)

        with self.assertRaises(ActionExecutionError) as context:
            await self.executor.execute(
                AgentActionRequest(action="list_jobs")
            )

        self.assertNotIn(
            "Sensitive internal details",
            str(context.exception),
        )

    async def test_list_registered_actions(self):
        self.executor.register_handler(
            "list_jobs",
            lambda request: {},
        )

        self.assertEqual(
            self.executor.list_registered_actions(),
            ["list_jobs"],
        )


if __name__ == "__main__":
    unittest.main()
