
import unittest
import re
from unittest.mock import patch

from langchain_core.messages import HumanMessage

from hireflow.schemas.assistant import (
    AssistantIntentResult,
)

from hireflow.services.intent_router import (
    classify_intent,
)


class FakeStructuredModel:
    """Fake Azure model for unit testing."""

    def __init__(self, result):
        self.result = result
        self.messages = None

    async def ainvoke(self, messages):
        self.messages = messages
        return self.result


class TestIntentRouter(unittest.IsolatedAsyncioTestCase):


    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_hinglish_job_creation(self, mock_factory):

        expected = AssistantIntentResult(
            intent="unsupported",
            confidence=0.70,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Python Developer JD generate karo."
        )

        self.assertEqual(result.intent, "create_job")

    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_draft_a_jd_command(self, mock_factory):

        expected = AssistantIntentResult(
            intent="unsupported",
            confidence=0.60,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Draft a JD."
        )

        self.assertEqual(result.intent, "create_job")

    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_hinglish_job_description_creation(
        self,
        mock_factory,
    ):

        expected = AssistantIntentResult(
            intent="unsupported",
            confidence=0.60,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Job description banao."
        )

        self.assertEqual(result.intent, "create_job")


    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_all_jobs_includes_archived(self, mock_factory):

        expected = AssistantIntentResult(
            intent="list_jobs",
            confidence=0.98,
            include_archived=False,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Show all jobs."
        )

        self.assertTrue(result.include_archived)

    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_active_jobs_excludes_archived(self, mock_factory):

        expected = AssistantIntentResult(
            intent="list_jobs",
            confidence=0.98,
            include_archived=True,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Show all active jobs."
        )

        self.assertFalse(result.include_archived)


    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_list_jobs_intent(self, mock_factory):

        expected = AssistantIntentResult(
            intent="list_jobs",
            confidence=0.98,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Show me all active jobs."
        )

        self.assertEqual(result.intent, "list_jobs")
        self.assertEqual(result.confidence, 0.98)

    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_get_job_details_intent(self, mock_factory):

        expected = AssistantIntentResult(
            intent="get_job_details",
            confidence=0.95,
            job_id=2,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Show details of job 2."
        )

        self.assertEqual(result.intent, "get_job_details")
        self.assertEqual(result.job_id, 2)

    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_missing_job_id_requests_clarification(
        self,
        mock_factory,
    ):

        expected = AssistantIntentResult(
            intent="get_application_status",
            confidence=0.90,
        )

        mock_factory.return_value = FakeStructuredModel(
            expected
        )

        result = await classify_intent(
            "Show application status."
        )

        self.assertTrue(result.needs_clarification)
        self.assertIsNotNone(
            result.clarification_question
        )

    @patch("hireflow.services.intent_router.create_intent_model")
    async def test_conversation_history_is_passed(
        self,
        mock_factory,
    ):

        expected = AssistantIntentResult(
            intent="get_job_details",
            confidence=0.95,
            job_id=2,
        )

        fake_model = FakeStructuredModel(expected)

        mock_factory.return_value = fake_model

        history = [
            {
                "role": "user",
                "content": "Tell me about job 2.",
            },
            {
                "role": "assistant",
                "content": "Job 2 is a Python Developer role.",
            },
        ]

        await classify_intent(
            "What skills are required?",
            conversation_history=history,
        )

        messages = fake_model.messages

        self.assertTrue(
            any(
                isinstance(message, HumanMessage)
                and message.content == "Tell me about job 2."
                for message in messages
            )
        )

    async def test_empty_question_is_rejected(self):

        with self.assertRaises(ValueError):

            await classify_intent("")

    async def test_long_question_is_rejected(self):

        with self.assertRaises(ValueError):

            await classify_intent("A" * 2001)


if __name__ == "__main__":
    unittest.main()
