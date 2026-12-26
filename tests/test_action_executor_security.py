
"""
HireFlow AI - Action Executor Security Tests
"""

import unittest
from unittest.mock import Mock

from hireflow.schemas.agent_action import AgentActionRequest
from hireflow.services.action_executor import (
    ActionExecutor,
    ActionExecutionError,
)


class TestActionExecutorSecurity(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.executor = ActionExecutor()

    async def test_email_not_sent_without_approval(self):
        handler = Mock(return_value={"sent": True})

        self.executor.register_handler("send_email", handler)

        with self.assertRaises(ActionExecutionError):
            await self.executor.execute(
                AgentActionRequest(action="send_email"),
                approval_granted=False,
            )

        handler.assert_not_called()

    async def test_job_not_published_without_approval(self):
        handler = Mock(return_value={"published": True})

        self.executor.register_handler("publish_job", handler)

        with self.assertRaises(ActionExecutionError):
            await self.executor.execute(
                AgentActionRequest(action="publish_job"),
                approval_granted=False,
            )

        handler.assert_not_called()

    async def test_screening_not_started_without_approval(self):
        handler = Mock(return_value={"completed": True})

        self.executor.register_handler(
            "screen_candidates",
            handler,
        )

        with self.assertRaises(ActionExecutionError):
            await self.executor.execute(
                AgentActionRequest(
                    action="screen_candidates",
                    job_id=10,
                )
            )

        handler.assert_not_called()

    async def test_scheduling_not_started_without_approval(self):
        handler = Mock(return_value={"scheduled": True})

        self.executor.register_handler(
            "schedule_interview",
            handler,
        )

        with self.assertRaises(ActionExecutionError):
            await self.executor.execute(
                AgentActionRequest(
                    action="schedule_interview",
                    job_id=10,
                )
            )

        handler.assert_not_called()

    async def test_approved_email_executes_once(self):
        handler = Mock(return_value={"sent": True})

        self.executor.register_handler("send_email", handler)

        result = await self.executor.execute(
            AgentActionRequest(action="send_email"),
            approval_granted=True,
        )

        self.assertEqual(result, {"sent": True})
        handler.assert_called_once()

    async def test_approval_does_not_bypass_missing_handler(self):
        with self.assertRaises(ActionExecutionError):
            await self.executor.execute(
                AgentActionRequest(action="send_email"),
                approval_granted=True,
            )


if __name__ == "__main__":
    unittest.main()
