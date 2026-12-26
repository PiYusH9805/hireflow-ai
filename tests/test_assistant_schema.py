
import unittest

from pydantic import ValidationError
from hireflow.schemas.assistant import ScreeningPreview
from hireflow.schemas.assistant import (
    AssistantIntentResult,
    AssistantResponse,
)


class TestAssistantSchema(unittest.TestCase):


    def test_screening_preview(self):

        preview = ScreeningPreview(
            job_id=3,
            job_title="Python Developer",
            total_applications=5,
            eligible_application_ids=[10, 11, 12],
            eligible_count=3,
            skipped_counts={
                "Ready for review": 2
            },
            approval_required=True,
        )

        self.assertEqual(preview.job_id, 3)

        self.assertEqual(
            preview.eligible_count,
            3,
        )

        self.assertTrue(
            preview.approval_required
        )

        self.assertEqual(
            len(preview.eligible_application_ids),
            3,
        )


    def test_valid_list_jobs_intent(self):

        result = AssistantIntentResult(
            intent="list_jobs",
            confidence=0.98,
            include_archived=False,
        )

        self.assertEqual(result.intent, "list_jobs")
        self.assertEqual(result.confidence, 0.98)

    def test_valid_get_job_details_intent(self):

        result = AssistantIntentResult(
            intent="get_job_details",
            confidence=0.95,
            job_id=1,
        )

        self.assertEqual(result.job_id, 1)

    def test_invalid_job_id(self):

        with self.assertRaises(ValidationError):

            AssistantIntentResult(
                intent="get_job_details",
                confidence=0.95,
                job_id=-1,
            )

    def test_invalid_confidence(self):

        with self.assertRaises(ValidationError):

            AssistantIntentResult(
                intent="list_jobs",
                confidence=1.5,
            )

    def test_invalid_intent(self):

        with self.assertRaises(ValidationError):

            AssistantIntentResult(
                intent="delete_everything",
                confidence=0.9,
            )

    
    def test_assistant_response_with_job_draft(self):

        from hireflow.schemas.jd import JobDraft

        draft = JobDraft(
            title="Python Developer",
            department="Engineering",
            location="Remote within India",
            work_mode="Remote",
            employment_type="Full-time",
            openings=2,
            experience=2,
            required_skills=["Python", "FastAPI"],
            preferred_skills=["Azure"],
            description="Develop and maintain backend applications.",
        )

        result = AssistantResponse(
            message="Your job description is ready for review.",
            intent="create_job",
            success=True,
            needs_approval=True,
            draft=draft,
        )

        self.assertEqual(
            result.draft.title,
            "Python Developer",
        )

        self.assertTrue(result.needs_approval)
        self.assertIsNotNone(result.draft)


    def test_assistant_response(self):

        result = AssistantResponse(
            message="I found three active jobs.",
            intent="list_jobs",
            success=True,
        )

        self.assertTrue(result.success)
        self.assertEqual(result.intent, "list_jobs")


if __name__ == "__main__":
    unittest.main()
