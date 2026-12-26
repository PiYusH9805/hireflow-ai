
import unittest

from unittest.mock import patch

from hireflow.schemas.jd import JobDraft

from hireflow.services.job_action_agent import (
    save_approved_job_draft,
)


class TestApprovedJobSave(unittest.TestCase):

    def setUp(self):

        self.draft = JobDraft(
            title="Python Developer",
            department="Engineering",
            location="Remote within India",
            work_mode="Remote",
            employment_type="Full-time",
            openings=2,
            experience=2,
            required_skills=["Python", "FastAPI", "SQL"],
            preferred_skills=["Azure"],
            description=(
                "Develop and maintain Python backend applications."
            ),
        )

    @patch(
        "hireflow.services.job_action_agent.save_job_for_owner"
    )
    def test_approved_draft_is_saved(self, mock_save):

        mock_save.return_value = 10

        result = save_approved_job_draft(
            self.draft,
            "recruiter@example.com",
        )

        self.assertEqual(result, 10)

        mock_save.assert_called_once()

        arguments = mock_save.call_args.kwargs

        self.assertEqual(
            arguments["owner_email"],
            "recruiter@example.com",
        )

        self.assertEqual(
            arguments["values"]["required_skills"],
            "Python, FastAPI, SQL",
        )

    @patch(
        "hireflow.services.job_action_agent.save_job_for_owner"
    )
    def test_invalid_owner_is_rejected(self, mock_save):

        with self.assertRaises(ValueError):

            save_approved_job_draft(
                self.draft,
                "",
            )

        mock_save.assert_not_called()

    @patch(
        "hireflow.services.job_action_agent.save_job_for_owner"
    )
    def test_invalid_draft_does_not_save(self, mock_save):

        invalid_draft = JobDraft(
            title="Python Developer",
            department="Engineering",
            location="Remote within India",
            work_mode="Remote",
            employment_type="Full-time",
            openings=2,
            experience=2,
            required_skills=[],
            preferred_skills=[],
            description=(
                "Develop and maintain Python backend applications."
            ),
        )

        with self.assertRaises(ValueError):

            save_approved_job_draft(
                invalid_draft,
                "recruiter@example.com",
            )

        mock_save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
