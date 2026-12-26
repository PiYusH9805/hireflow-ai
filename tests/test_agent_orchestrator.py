
import unittest

from hireflow.services.agent_registry import (
    AgentRegistry,
)
from hireflow.services.agent_orchestrator import (
    AgentOrchestrator,
    AgentOrchestrationError,
)


class TestAgentOrchestrator(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.registry = AgentRegistry()
        self.orchestrator = AgentOrchestrator(self.registry)

    async def test_execute_callable_agent(self):
        self.registry.register(
            "resume",
            lambda payload: {"result": payload["name"]},
        )

        result = await self.orchestrator.execute(
            "resume",
            {"name": "Candidate A"},
        )

        self.assertEqual(
            result,
            {"result": "Candidate A"},
        )

    async def test_execute_async_agent(self):

        async def async_agent(payload):
            return {"status": payload["status"]}

        self.registry.register("async_agent", async_agent)

        result = await self.orchestrator.execute(
            "async_agent",
            {"status": "completed"},
        )

        self.assertEqual(
            result,
            {"status": "completed"},
        )

    async def test_execute_invoke_agent(self):

        class FakeAgent:
            def invoke(self, payload):
                return {"received": payload}

        self.registry.register("matching", FakeAgent())

        result = await self.orchestrator.execute(
            "matching",
            {"job_id": 1},
        )

        self.assertEqual(
            result,
            {"received": {"job_id": 1}},
        )

    async def test_execute_unknown_agent(self):

        with self.assertRaises(AgentOrchestrationError):
            await self.orchestrator.execute(
                "unknown",
                {},
            )

    async def test_invalid_payload(self):
        with self.assertRaises(AgentOrchestrationError):
            await self.orchestrator.execute(
                "resume",
                "invalid",
            )

    async def test_agent_execution_failure(self):

        def failing_agent(payload):
            raise ValueError("Internal error")

        self.registry.register("failing", failing_agent)

        with self.assertRaises(AgentOrchestrationError):
            await self.orchestrator.execute(
                "failing",
                {},
            )

    async def test_list_available_agents(self):
        self.registry.register("resume", object())
        self.registry.register("matching", object())

        self.assertEqual(
            self.orchestrator.list_available_agents(),
            ["matching", "resume"],
        )


if __name__ == "__main__":
    unittest.main()
