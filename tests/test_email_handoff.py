import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from streamlit.testing.v1 import AppTest

from hireflow.repositories import jobs
from hireflow.schemas.assistant import AssistantIntentResult
from hireflow.workflows.assistant_workflow import run_assistant_workflow


class EmailHandoffTests(unittest.IsolatedAsyncioTestCase):
    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_completed_draft_produces_editable_fields(self, classify):
        classify.return_value = AssistantIntentResult(intent='draft_email', confidence=0.9)
        result = await run_assistant_workflow('Draft a follow-up email', owner_email='owner@example.com')
        self.assertEqual(result.next_page, 'Recruiter email')
        self.assertIn('Application follow-up', result.email_draft['subject'])
        self.assertIn('[Candidate name]', result.email_draft['body'])
        self.assertNotIn('No email was sent', result.email_draft['body'])

    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_ambiguous_draft_does_not_offer_handoff(self, classify):
        classify.return_value = AssistantIntentResult(intent='draft_email', confidence=0.9)
        result = await run_assistant_workflow('Draft an email', owner_email='owner@example.com')
        self.assertIsNone(result.next_page)
        self.assertIsNone(result.email_draft)

    @patch('hireflow.workflows.assistant_workflow.classify_intent', new_callable=AsyncMock)
    async def test_negated_outcome_does_not_offer_selection_handoff(self, classify):
        classify.return_value = AssistantIntentResult(intent='draft_email', confidence=0.9)
        result = await run_assistant_workflow('Draft email for candidate not shortlisted', owner_email='owner@example.com')
        self.assertIn('Which email', result.message)
        self.assertIsNone(result.next_page)
        self.assertIsNone(result.email_draft)


class EmailHandoffUITests(unittest.TestCase):
    def test_handoff_prefills_editable_form_without_sending(self):
        def page():
            from hireflow.ui.gmail import gmail_page
            gmail_page('owner@example.com')

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(jobs, 'DATA_DIR', root), patch.object(jobs, 'DATABASE_PATH', root / 'test.db'), \
                 patch('hireflow.ui.gmail.gmail_account', return_value=None), \
                 patch('hireflow.ui.gmail.send_draft') as send:
                app = AppTest.from_function(page, default_timeout=20)
                app.session_state['gmail_handoff'] = {'subject': 'Subject [Job title]', 'body': 'Hello [Candidate name]'}
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual(next(x for x in app.text_input if x.label == 'Subject').value, 'Subject [Job title]')
                self.assertEqual(next(x for x in app.text_input if x.label == 'Recipient email').value, '')
                self.assertEqual(next(x for x in app.text_area if x.label == 'Message').value, 'Hello [Candidate name]')
                send.assert_not_called()
