import unittest
from unittest.mock import patch
from hireflow.services.intent_router import classify_intent, _local_read_only_intent


class LocalIntentTests(unittest.IsolatedAsyncioTestCase):
    async def test_explicit_local_commands_do_not_require_model(self):
        cases = [('Draft an offer letter', 'draft_offer'),
                 ('Create an onboarding checklist', 'onboarding_checklist'),
                 ('Show hiring report', 'generate_hiring_report'),
                 ('Check jobs for seven-day application review', 'review_application_counts')]
        with patch('hireflow.services.intent_router.create_intent_model') as factory:
            for text, expected in cases:
                with self.subTest(text=text):
                    self.assertEqual((await classify_intent(text)).intent, expected)
            factory.assert_not_called()

    def test_negation_or_external_actions_do_not_match(self):
        for text in ['Do not draft an offer letter', 'Draft and send offer letter',
                     'Create onboarding checklist and buy equipment', 'Never show hiring report']:
            with self.subTest(text=text):
                self.assertIsNone(_local_read_only_intent(text))

    async def test_hinglish_local_commands(self):
        cases = [
            ('Hiring report dikha do', 'generate_hiring_report'),
            ('Offer letter bana do', 'draft_offer'),
            ('Onboarding checklist taiyar karo', 'onboarding_checklist'),
            ('7 din applications check karo', 'review_application_counts'),
        ]
        with patch('hireflow.services.intent_router.create_intent_model') as factory:
            for question, intent in cases:
                with self.subTest(question=question):
                    self.assertEqual((await classify_intent(question)).intent, intent)
            factory.assert_not_called()

    async def test_combined_and_negated_requests_are_not_overridden(self):
        from unittest.mock import AsyncMock
        from hireflow.schemas.assistant import AssistantIntentResult
        cases = [
            'Compare candidates for job 3 and send email',
            'Job 3 candidates compare karo aur mail bhejo',
            'Candidates mat compare karo job 3',
            'Job JD banao aur mail bhejo',
            'Hiring report dikhao aur email bhejo',
        ]
        model = AsyncMock()
        model.ainvoke.return_value = AssistantIntentResult(intent='send_email', confidence=0.9)
        with patch('hireflow.services.intent_router.create_intent_model', return_value=model):
            for question in cases:
                with self.subTest(question=question):
                    self.assertEqual((await classify_intent(question)).intent, 'send_email')
        self.assertEqual(model.ainvoke.await_count, len(cases))

    async def test_comparison_without_job_id_asks(self):
        result = await classify_intent('Candidates compare karo')
        self.assertEqual(result.intent, 'compare_candidates')
        self.assertTrue(result.needs_clarification)
        self.assertIsNone(result.job_id)
