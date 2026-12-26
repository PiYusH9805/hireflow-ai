
import unittest
from unittest.mock import patch

from hireflow.services.comparison_service import (
    compare_candidates_for_owner,
)


class TestComparisonSecurity(unittest.TestCase):

    @patch(
        "hireflow.services.comparison_service.applications."
        "list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.comparison_service.jobs."
        "get_job_for_owner"
    )
    def test_other_recruiter_cannot_access_job(
        self,
        mock_get_job,
        mock_list_applications,
    ):
        # Job does not belong to this recruiter.
        mock_get_job.return_value = None

        with self.assertRaises(Exception):
            compare_candidates_for_owner(
                job_id=10,
                owner_email="other@example.com",
            )

        # Applications must not be fetched.
        mock_list_applications.assert_not_called()

    @patch(
        "hireflow.services.comparison_service.jobs."
        "get_job_for_owner"
    )
    def test_invalid_job_id_is_rejected(self, mock_get_job):

        with self.assertRaises(Exception):
            compare_candidates_for_owner(
                job_id=0,
                owner_email="recruiter@example.com",
            )

        mock_get_job.assert_not_called()

    @patch(
        "hireflow.services.comparison_service.jobs."
        "get_job_for_owner"
    )
    def test_empty_owner_email_is_rejected(self, mock_get_job):

        with self.assertRaises(Exception):
            compare_candidates_for_owner(
                job_id=10,
                owner_email="",
            )

        mock_get_job.assert_not_called()


if __name__ == "__main__":
    unittest.main()
