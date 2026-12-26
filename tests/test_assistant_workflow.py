
import unittest
from unittest.mock import AsyncMock, patch

from hireflow.schemas.assistant import AssistantIntentResult

from hireflow.schemas.comparison import (
    CandidateComparisonResult,
    ComparisonCandidate,
    CandidateComparisonAssessment,
)

from hireflow.workflows.assistant_workflow import (
    run_assistant_workflow,
)


class TestAssistantWorkflow(unittest.IsolatedAsyncioTestCase):

    # ------------------------------------------
    # TEST 1: SUCCESSFUL CANDIDATE COMPARISON
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.compare_candidates_for_owner"
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_successful_candidate_comparison(
        self,
        mock_classify,
        mock_compare,
    ):

        mock_classify.return_value = AssistantIntentResult(
            intent="compare_candidates",
            confidence=0.98,
            job_id=3,
        )

        comparison = CandidateComparisonResult(
            job_id=3,
            job_title="Python Developer",
            candidates=[
                ComparisonCandidate(
                    application_id=101,
                    candidate_label="Candidate #101",
                    assessments=[
                        CandidateComparisonAssessment(
                            criterion_id="python",
                            status="supported",
                            explanation="Strong Python knowledge.",
                            evidence=[],
                        )
                    ],
                ),
                ComparisonCandidate(
                    application_id=102,
                    candidate_label="Candidate #102",
                    assessments=[
                        CandidateComparisonAssessment(
                            criterion_id="python",
                            status="partial",
                            explanation="Basic Python knowledge.",
                            evidence=[],
                        )
                    ],
                ),
            ],
            criteria_comparison=[],
            limitations=[],
            approval_required=False,
        )

        mock_compare.return_value = comparison

        result = await run_assistant_workflow(
            question="Compare candidates for job 3.",
            owner_email="recruiter@example.com",
        )

        self.assertTrue(result.success)
        self.assertEqual(result.intent, "compare_candidates")
        self.assertIsNotNone(result.comparison_result)

        self.assertIn(
            "Candidate Comparison: Python Developer",
            result.message,
        )

        mock_compare.assert_called_once_with(
            3,
            "recruiter@example.com",
        )

    # ------------------------------------------
    # TEST 2: COMPARISON WITHOUT OWNER
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.compare_candidates_for_owner"
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_comparison_without_owner_is_rejected(
        self,
        mock_classify,
        mock_compare,
    ):

        mock_classify.return_value = AssistantIntentResult(
            intent="compare_candidates",
            confidence=0.98,
            job_id=3,
        )

        result = await run_assistant_workflow(
            question="Compare candidates for job 3."
        )

        self.assertFalse(result.success)
        self.assertEqual(result.intent, "compare_candidates")

        mock_compare.assert_not_called()

    # ------------------------------------------
    # TEST 3: COMPARISON SERVICE ERROR
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.compare_candidates_for_owner"
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_comparison_service_error(
        self,
        mock_classify,
        mock_compare,
    ):

        mock_classify.return_value = AssistantIntentResult(
            intent="compare_candidates",
            confidence=0.98,
            job_id=3,
        )

        mock_compare.side_effect = Exception(
            "Comparison failed."
        )

        result = await run_assistant_workflow(
            question="Compare candidates for job 3.",
            owner_email="recruiter@example.com",
        )

        self.assertFalse(result.success)

        mock_compare.assert_called_once_with(
            3,
            "recruiter@example.com",
        )

    # ------------------------------------------
    # TEST 4: SCREENING PREVIEW
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.prepare_job_screening"
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_screening_preview_requires_approval(
        self,
        mock_classify,
        mock_preview,
    ):

        mock_classify.return_value = AssistantIntentResult(
            intent="screen_candidates",
            confidence=0.98,
            job_id=3,
        )

        mock_preview.return_value = {
            "job_id": 3,
            "job_title": "Python Developer",
            "total_applications": 5,
            "eligible_application_ids": [10, 11, 12],
            "eligible_count": 3,
            "skipped_counts": {"Ready for review": 2},
            "approval_required": True,
        }

        result = await run_assistant_workflow(
            question="Analyse resumes for job 3.",
            owner_email="recruiter@example.com",
        )

        self.assertTrue(result.success)
        self.assertTrue(result.needs_approval)
        self.assertEqual(result.screening_preview.eligible_count, 3)

        mock_preview.assert_called_once_with(
            3,
            "recruiter@example.com",
        )

    # ------------------------------------------
    # TEST 5: EMPTY SCREENING PREVIEW
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.prepare_job_screening"
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_empty_screening_preview_needs_no_approval(
        self,
        mock_classify,
        mock_preview,
    ):

        mock_classify.return_value = AssistantIntentResult(
            intent="screen_candidates",
            confidence=0.98,
            job_id=3,
        )

        mock_preview.return_value = {
            "job_id": 3,
            "job_title": "Python Developer",
            "total_applications": 2,
            "eligible_application_ids": [],
            "eligible_count": 0,
            "skipped_counts": {"Ready for review": 2},
            "approval_required": True,
        }

        result = await run_assistant_workflow(
            question="Analyse resumes for job 3.",
            owner_email="recruiter@example.com",
        )

        self.assertFalse(result.needs_approval)
        self.assertEqual(result.screening_preview.eligible_count, 0)

    # ------------------------------------------
    # TEST 6: SCREENING WITHOUT OWNER
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.prepare_job_screening"
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_screening_without_owner_is_rejected(
        self,
        mock_classify,
        mock_preview,
    ):

        mock_classify.return_value = AssistantIntentResult(
            intent="screen_candidates",
            confidence=0.98,
            job_id=3,
        )

        result = await run_assistant_workflow(
            question="Analyse resumes for job 3.",
        )

        self.assertFalse(result.success)
        mock_preview.assert_not_called()

    # ------------------------------------------
    # TEST 7: LIST JOBS
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.list_hiring_jobs",
        new_callable=AsyncMock,
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_list_jobs(self, mock_classify, mock_list):

        mock_classify.return_value = AssistantIntentResult(
            intent="list_jobs",
            confidence=0.98,
        )

        mock_list.return_value = [
            {
                "job_id": 1,
                "title": "Python Developer",
                "status": "Active",
                "location": "Indore",
            }
        ]

        result = await run_assistant_workflow("Show all jobs.", owner_email="recruiter@example.com")

        self.assertTrue(result.success)
        self.assertIn("Python Developer", result.message)
        mock_list.assert_awaited_once_with(include_archived=False, owner_email="recruiter@example.com")

    # ------------------------------------------
    # TEST 8: JOB DETAILS
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.get_job_details",
        new_callable=AsyncMock,
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_get_job_details(self, mock_classify, mock_details):

        mock_classify.return_value = AssistantIntentResult(
            intent="get_job_details",
            confidence=0.95,
            job_id=1,
        )

        mock_details.return_value = {
            "found": True,
            "job": {
                "job_id": 1,
                "title": "Python Developer",
                "department": "Engineering",
                "location": "Indore",
                "experience_years": 2,
                "required_skills": ["Python", "SQL"],
                "status": "Active",
                "description": "Python development role.",
            },
        }

        result = await run_assistant_workflow(
            "Show job 1 details.", owner_email="recruiter@example.com"
        )

        self.assertTrue(result.success)
        self.assertIn("Python Developer", result.message)
        mock_details.assert_awaited_once_with(1, owner_email="recruiter@example.com")

    # ------------------------------------------
    # TEST 9: APPLICATION STATUS
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.get_application_status",
        new_callable=AsyncMock,
    )
    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_application_status(self, mock_classify, mock_status):

        mock_classify.return_value = AssistantIntentResult(
            intent="get_application_status",
            confidence=0.95,
            job_id=1,
        )

        mock_status.return_value = {
            "found": True,
            "job_id": 1,
            "job_title": "Python Developer",
            "total_applications": 5,
            "processing_status_counts": {
                "Completed": 3,
                "Pending": 2,
            },
        }

        result = await run_assistant_workflow(
            "Show application status for job 1.", owner_email="recruiter@example.com"
        )

        self.assertTrue(result.success)
        self.assertIn("Total applications: 5", result.message)
        mock_status.assert_awaited_once_with(1, owner_email="recruiter@example.com")

    # ------------------------------------------
    # TEST 10: CLARIFICATION
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_clarification(self, mock_classify):

        mock_classify.return_value = AssistantIntentResult(
            intent="get_job_details",
            confidence=0.90,
            needs_clarification=True,
            clarification_question="Which job ID?",
        )

        result = await run_assistant_workflow("Show job details.")

        self.assertFalse(result.success)
        self.assertEqual(result.message, "Which job ID?")

    # ------------------------------------------
    # TEST 11: FUTURE ACTION NOT EXECUTED
    # ------------------------------------------

    @patch(
        "hireflow.workflows.assistant_workflow.classify_intent",
        new_callable=AsyncMock,
    )
    async def test_future_action_is_not_executed(self, mock_classify):

        mock_classify.return_value = AssistantIntentResult(
            intent="send_email",
            confidence=0.95,
        )

        result = await run_assistant_workflow(
            "Send an email to shortlisted candidates."
        )

        self.assertTrue(result.success)
        self.assertEqual(result.next_page, "Recruiter email")
        self.assertIn("approval", result.message)

    # ------------------------------------------
    # TEST 12: EMPTY QUESTION
    # ------------------------------------------

    async def test_empty_question_is_rejected(self):

        with self.assertRaises(ValueError):
            await run_assistant_workflow("")

    # ------------------------------------------
    # TEST 13: LONG QUESTION
    # ------------------------------------------

    async def test_long_question_is_rejected(self):

        with self.assertRaises(ValueError):
            await run_assistant_workflow("A" * 2001)


if __name__ == "__main__":
    unittest.main()
