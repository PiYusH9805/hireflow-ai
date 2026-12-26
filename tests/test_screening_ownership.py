
import unittest

from unittest.mock import patch

from hireflow.workflows.screening import (
    run_screening_for_owner,
)

from hireflow.schemas.resumes import WorkflowError


class TestScreeningOwnership(unittest.TestCase):

    def setUp(self):

        self.owner = "recruiter@example.com"

        self.application = {
            "id": 10,
            "job_id": 5,
            "extraction": {
                "blocks": [],
                "warnings": [],
            },
        }

        self.job = {
            "id": 5,
            "status": "Draft",
            "revision": 1,
        }

    @patch(
        "hireflow.workflows.screening._execute_screening"
    )
    @patch(
        "hireflow.workflows.screening.jobs.get_job_for_owner"
    )
    @patch(
        "hireflow.workflows.screening.applications.get_application_for_jobs"
    )
    @patch(
        "hireflow.workflows.screening.jobs.list_jobs_for_owner"
    )
    def test_owner_can_screen_application(
        self,
        mock_list_jobs,
        mock_get_application,
        mock_get_job,
        mock_execute,
    ):

        mock_list_jobs.return_value = [
            {"id": 5}
        ]

        mock_get_application.return_value = (
            self.application
        )

        mock_get_job.return_value = self.job

        mock_execute.return_value = {
            "accuracy": "example"
        }

        result = run_screening_for_owner(
            10,
            self.owner,
        )

        self.assertEqual(
            result["accuracy"],
            "example",
        )

        mock_get_application.assert_called_once_with(
            10,
            [5],
        )

        mock_execute.assert_called_once()

    @patch(
        "hireflow.workflows.screening._execute_screening"
    )
    @patch(
        "hireflow.workflows.screening.applications.get_application_for_jobs"
    )
    @patch(
        "hireflow.workflows.screening.jobs.list_jobs_for_owner"
    )
    def test_foreign_application_is_rejected(
        self,
        mock_list_jobs,
        mock_get_application,
        mock_execute,
    ):

        mock_list_jobs.return_value = [
            {"id": 20}
        ]

        mock_get_application.return_value = None

        with self.assertRaises(WorkflowError):

            run_screening_for_owner(
                10,
                self.owner,
            )

        mock_execute.assert_not_called()

    @patch(
        "hireflow.workflows.screening._execute_screening"
    )
    @patch(
        "hireflow.workflows.screening.applications.get_application_for_jobs"
    )
    @patch(
        "hireflow.workflows.screening.jobs.list_jobs_for_owner"
    )
    def test_invalid_owner_is_rejected(
        self,
        mock_list_jobs,
        mock_get_application,
        mock_execute,
    ):

        with self.assertRaises(ValueError):

            run_screening_for_owner(
                10,
                "",
            )

        mock_list_jobs.assert_not_called()
        mock_execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
