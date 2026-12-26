
import unittest

from unittest.mock import patch

from hireflow.services.screening_assistant import (
    prepare_job_screening,
    run_job_screening,
)

from hireflow.schemas.resumes import WorkflowError


class TestScreeningAssistant(unittest.TestCase):

    def setUp(self):

        self.owner = "recruiter@example.com"

        self.job = {
            "id": 3,
            "title": "Python Developer",
            "status": "Draft",
        }

        self.applications = [
            {
                "id": 10,
                "job_id": 3,
                "processing_status": "Uploaded",
            },
            {
                "id": 11,
                "job_id": 3,
                "processing_status": "Uploaded",
            },
            {
                "id": 12,
                "job_id": 3,
                "processing_status": "Ready for review",
            },
            {
                "id": 13,
                "job_id": 3,
                "processing_status": "Failed",
            },
        ]

    @patch(
        "hireflow.services.screening_assistant.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.screening_assistant.jobs.list_jobs_for_owner"
    )
    def test_prepare_screening_preview(
        self,
        mock_jobs,
        mock_applications,
    ):

        mock_jobs.return_value = [self.job]

        mock_applications.return_value = self.applications

        result = prepare_job_screening(
            3,
            self.owner,
        )

        self.assertEqual(result["eligible_count"], 3)

        self.assertEqual(
            result["eligible_application_ids"],
            [10, 11, 13],
        )

        self.assertEqual(
            result["skipped_counts"]["Ready for review"],
            1,
        )

        mock_applications.assert_called_once_with([3])

    @patch(
        "hireflow.services.screening_assistant.jobs.list_jobs_for_owner"
    )
    def test_foreign_job_is_rejected(
        self,
        mock_jobs,
    ):

        mock_jobs.return_value = []

        with self.assertRaises(WorkflowError):

            prepare_job_screening(
                3,
                self.owner,
            )

    @patch(
        "hireflow.services.screening_assistant.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.screening_assistant.jobs.list_jobs_for_owner"
    )
    def test_archived_job_is_rejected(
        self,
        mock_jobs,
        mock_applications,
    ):

        archived_job = {
            **self.job,
            "status": "Archived",
        }

        mock_jobs.return_value = [archived_job]

        with self.assertRaises(WorkflowError):

            prepare_job_screening(
                3,
                self.owner,
            )

        mock_applications.assert_not_called()

    @patch(
        "hireflow.services.screening_assistant.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.screening_assistant.jobs.list_jobs_for_owner"
    )
    def test_no_eligible_resumes(
        self,
        mock_jobs,
        mock_applications,
    ):

        mock_jobs.return_value = [self.job]

        mock_applications.return_value = [
            {
                "id": 12,
                "job_id": 3,
                "processing_status": "Ready for review",
            }
        ]

        result = prepare_job_screening(
            3,
            self.owner,
        )

        self.assertEqual(result["eligible_count"], 0)

    @patch(
        "hireflow.services.screening_assistant.run_screening_for_owner"
    )
    @patch(
        "hireflow.services.screening_assistant.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.screening_assistant.jobs.list_jobs_for_owner"
    )
    def test_approved_batch_executes(
        self,
        mock_jobs,
        mock_applications,
        mock_screen,
    ):

        mock_jobs.return_value = [self.job]

        mock_applications.return_value = self.applications

        result = run_job_screening(
            3,
            self.owner,
            [10, 11],
        )

        self.assertEqual(result["attempted"], 2)

        self.assertEqual(result["completed_count"], 2)

        self.assertEqual(result["failed_count"], 0)

        self.assertEqual(
            mock_screen.call_count,
            2,
        )

    @patch(
        "hireflow.services.screening_assistant.run_screening_for_owner"
    )
    @patch(
        "hireflow.services.screening_assistant.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.screening_assistant.jobs.list_jobs_for_owner"
    )
    def test_foreign_application_is_never_screened(
        self,
        mock_jobs,
        mock_applications,
        mock_screen,
    ):

        mock_jobs.return_value = [self.job]

        mock_applications.return_value = self.applications

        with self.assertRaises(WorkflowError):

            run_job_screening(
                3,
                self.owner,
                [999],
            )

        mock_screen.assert_not_called()

    @patch(
        "hireflow.services.screening_assistant.run_screening_for_owner"
    )
    @patch(
        "hireflow.services.screening_assistant.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.screening_assistant.jobs.list_jobs_for_owner"
    )
    def test_duplicate_application_ids_rejected(
        self,
        mock_jobs,
        mock_applications,
        mock_screen,
    ):

        with self.assertRaises(ValueError):

            run_job_screening(
                3,
                self.owner,
                [10, 10],
            )

        mock_jobs.assert_not_called()
        mock_screen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
