import unittest
from unittest.mock import AsyncMock, patch

from hireflow.schemas.assistant import AssistantIntentResult
from hireflow.workflows.assistant_workflow import run_assistant_workflow


class AssistantNavigationTests(unittest.IsolatedAsyncioTestCase):
    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_interview_request_links_to_preparation(self, classify):
        classify.return_value = AssistantIntentResult(intent='prepare_interview', confidence=0.9)
        result = await run_assistant_workflow('Prepare interview questions', owner_email='owner@example.com')
        self.assertEqual(result.next_page, 'Interviews')
        self.assertTrue(result.success)

    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_explicit_application_id_is_preserved(self, classify):
        classify.return_value = AssistantIntentResult(intent='prepare_interview', confidence=0.9)
        result = await run_assistant_workflow('Prepare interview for application ID 12 in job 3', owner_email='owner@example.com')
        self.assertEqual(result.application_id, 12)
        result = await run_assistant_workflow('Prepare interview for job 3', owner_email='owner@example.com')
        self.assertIsNone(result.application_id)

    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_schedule_request_only_links_to_approval_screen(self, classify):
        classify.return_value = AssistantIntentResult(intent='schedule_interview', confidence=0.9)
        result = await run_assistant_workflow('Schedule interview', owner_email='owner@example.com')
        self.assertEqual(result.next_page, 'Scheduling')
        self.assertIn('approve', result.message)
