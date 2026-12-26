import unittest
from unittest.mock import AsyncMock, patch

from hireflow.schemas.assistant import AssistantIntentResult
from hireflow.workflows.assistant_workflow import run_assistant_workflow


class OnboardingDraftTests(unittest.IsolatedAsyncioTestCase):
    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_offer_is_a_draft_with_unfilled_terms(self, classify):
        classify.return_value = AssistantIntentResult(intent='draft_offer', confidence=0.9)
        result = await run_assistant_workflow('Draft an offer letter', owner_email='owner@example.com')
        self.assertTrue(result.success)
        self.assertIn('[Approved compensation and benefits]', result.message)
        self.assertIn('No email was sent', result.message)

    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_checklist_does_not_perform_actions(self, classify):
        classify.return_value = AssistantIntentResult(intent='onboarding_checklist', confidence=0.9)
        result = await run_assistant_workflow('Create an onboarding checklist', owner_email='owner@example.com')
        self.assertTrue(result.success)
        self.assertIn('No account, email, purchase or delivery', result.message)

    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_anonymous_request_fails_closed(self, classify):
        classify.return_value = AssistantIntentResult(intent='draft_offer', confidence=0.9)
        result = await run_assistant_workflow('Draft an offer letter')
        self.assertFalse(result.success)
