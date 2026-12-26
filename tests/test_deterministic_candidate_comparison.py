import unittest
from unittest.mock import patch

from hireflow.services.intent_router import classify_intent


class TestDeterministicCandidateComparison(unittest.IsolatedAsyncioTestCase):
    async def test_explicit_comparison_keeps_job_id_without_model_call(self):
        with patch("hireflow.services.intent_router.create_intent_model") as model:
            result = await classify_intent("Job ID 3 ke candidates compare karo")

        model.assert_not_called()
        self.assertEqual(result.intent, "compare_candidates")
        self.assertEqual(result.job_id, 3)
        self.assertFalse(result.needs_clarification)

    async def test_comparison_without_job_id_asks_for_clarification(self):
        with patch("hireflow.services.intent_router.create_intent_model") as model:
            result = await classify_intent("Compare all eligible candidates")

        model.assert_not_called()
        self.assertEqual(result.intent, "compare_candidates")
        self.assertIsNone(result.job_id)
        self.assertTrue(result.needs_clarification)

    def test_negative_comparison_is_not_treated_as_a_command(self):
        from hireflow.services.intent_router import _is_candidate_comparison_request

        self.assertFalse(_is_candidate_comparison_request("Do not compare candidates"))
