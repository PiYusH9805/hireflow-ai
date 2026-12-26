
import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage


class FakeAssistant:
    """Fake assistant for offline testing."""

    async def ainvoke(self, data, config=None):
        return {
            "messages": [
                AIMessage(
                    content="There are 3 active hiring jobs."
                )
            ]
        }


class TestMCPAssistant(unittest.IsolatedAsyncioTestCase):

    @patch(
        "hireflow.services.mcp_assistant.create_mcp_assistant",
        return_value=FakeAssistant()
    )
    async def test_assistant_returns_ai_response(self, mock_create):

        from hireflow.services.mcp_assistant import ask_mcp_assistant

        result = await ask_mcp_assistant(
            "How many active hiring jobs are there?",
            owner_email="recruiter@example.com",
        )

        self.assertIsInstance(result, str)
        self.assertIn("3 active hiring jobs", result)

        mock_create.assert_called_once()


if __name__ == "__main__":
    unittest.main()
