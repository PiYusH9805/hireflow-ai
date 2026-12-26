
import unittest
from unittest.mock import patch

from hireflow.services.comparison_service import (
    get_latest_valid_evaluation,
    prepare_candidate,
    build_criteria_comparison,
    compare_candidates_for_owner,
)

from hireflow.schemas.resumes import WorkflowError


class TestComparisonService(unittest.TestCase):

    def setUp(self):
        self.job = {
            "id": 1,
            "title": "Python Developer",
            "revision": 2,
        }

        self.owner_email = "recruiter@example.com"

        self.application_1 = {"id": 101}
        self.application_2 = {"id": 102}

        self.evaluation_1 = {
            "job_revision": 2,
            "result_json": {
                "criteria": [
                    {
                        "id": "python",
                        "name": "Python Knowledge",
                    },
                    {
                        "id": "sql",
                        "name": "SQL Knowledge",
                    },
                ],
                "assessments": [
                    {
                        "criterion_id": "python",
                        "status": "supported",
                        "explanation": "Strong Python experience.",
                        "evidence": [],
                    },
                    {
                        "criterion_id": "sql",
                        "status": "partial",
                        "explanation": "Basic SQL knowledge.",
                        "evidence": [],
                    },
                ],
            },
        }

        self.evaluation_2 = {
            "job_revision": 2,
            "result_json": {
                "criteria": [
                    {
                        "id": "python",
                        "name": "Python Knowledge",
                    },
                    {
                        "id": "sql",
                        "name": "SQL Knowledge",
                    },
                ],
                "assessments": [
                    {
                        "criterion_id": "python",
                        "status": "partial",
                        "explanation": "Some Python experience.",
                        "evidence": [],
                    },
                    {
                        "criterion_id": "sql",
                        "status": "supported",
                        "explanation": "Good SQL experience.",
                        "evidence": [],
                    },
                ],
            },
        }

    # ------------------------------------------
    # TEST 1: GET LATEST VALID EVALUATION
    # ------------------------------------------

    @patch(
        "hireflow.services.comparison_service.applications.list_evaluations"
    )
    def test_get_latest_valid_evaluation(self, mock_list):

        mock_list.return_value = [
            {"job_revision": 3, "result_json": {}},
            {"job_revision": 2, "result_json": {"assessments": []}},
            {"job_revision": 1, "result_json": {}},
        ]

        result = get_latest_valid_evaluation(101, 2)

        self.assertEqual(result["job_revision"], 2)
        mock_list.assert_called_once_with(101)

    # ------------------------------------------
    # TEST 2: NO CURRENT REVISION EVALUATION
    # ------------------------------------------

    @patch(
        "hireflow.services.comparison_service.applications.list_evaluations"
    )
    def test_no_current_revision_evaluation(self, mock_list):

        mock_list.return_value = [
            {"job_revision": 1, "result_json": {}},
            {"job_revision": 3, "result_json": {}},
        ]

        result = get_latest_valid_evaluation(101, 2)

        self.assertIsNone(result)

    # ------------------------------------------
    # TEST 3: PREPARE CANDIDATE
    # ------------------------------------------

    def test_prepare_candidate(self):

        result = prepare_candidate(
            self.application_1,
            self.evaluation_1,
        )

        self.assertEqual(result.application_id, 101)
        self.assertEqual(result.candidate_label, "Candidate #101")
        self.assertEqual(len(result.assessments), 2)
        self.assertEqual(
            result.assessments[0].status,
            "supported",
        )

    # ------------------------------------------
    # TEST 4: INVALID ASSESSMENT DATA
    # ------------------------------------------

    def test_prepare_candidate_invalid_assessment(self):

        invalid_evaluation = {
            "result_json": {
                "assessments": [
                    {
                        "criterion_id": "python",
                        "status": "invalid_status",
                        "explanation": "Invalid assessment.",
                        "evidence": [],
                    }
                ]
            }
        }

        with self.assertRaises(WorkflowError):

            prepare_candidate(
                self.application_1,
                invalid_evaluation,
            )

    # ------------------------------------------
    # TEST 5: BUILD CRITERIA COMPARISON
    # ------------------------------------------

    def test_build_criteria_comparison(self):

        candidate_1 = prepare_candidate(
            self.application_1,
            self.evaluation_1,
        )

        candidate_2 = prepare_candidate(
            self.application_2,
            self.evaluation_2,
        )

        criteria = [
            {"id": "python", "name": "Python Knowledge"},
            {"id": "sql", "name": "SQL Knowledge"},
        ]

        result = build_criteria_comparison(
            [candidate_1, candidate_2],
            criteria,
        )

        self.assertEqual(len(result), 2)

        self.assertEqual(
            result[0].candidate_statuses["101"],
            "supported",
        )

        self.assertEqual(
            result[0].candidate_statuses["102"],
            "partial",
        )

        self.assertEqual(
            result[1].candidate_statuses["101"],
            "partial",
        )

        self.assertEqual(
            result[1].candidate_statuses["102"],
            "supported",
        )

    # ------------------------------------------
    # TEST 6: INVALID JOB ID
    # ------------------------------------------

    def test_invalid_job_id(self):

        with self.assertRaises(WorkflowError):

            compare_candidates_for_owner(
                0,
                self.owner_email,
            )

    # ------------------------------------------
    # TEST 7: JOB OWNERSHIP CHECK
    # ------------------------------------------

    @patch(
        "hireflow.services.comparison_service.jobs.normalize_owner_email"
    )
    @patch(
        "hireflow.services.comparison_service.jobs.get_job_for_owner"
    )
    def test_job_access_denied(
        self,
        mock_get_job,
        mock_normalize,
    ):

        mock_normalize.return_value = self.owner_email
        mock_get_job.return_value = None

        with self.assertRaises(WorkflowError):

            compare_candidates_for_owner(
                1,
                self.owner_email,
            )

        mock_get_job.assert_called_once_with(
            1,
            self.owner_email,
        )

    # ------------------------------------------
    # TEST 8: SUCCESSFUL CANDIDATE COMPARISON
    # ------------------------------------------

    @patch(
        "hireflow.services.comparison_service.applications.list_evaluations"
    )
    @patch(
        "hireflow.services.comparison_service.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.comparison_service.jobs.get_job_for_owner"
    )
    @patch(
        "hireflow.services.comparison_service.jobs.normalize_owner_email"
    )
    def test_successful_comparison(
        self,
        mock_normalize,
        mock_get_job,
        mock_list_applications,
        mock_list_evaluations,
    ):

        mock_normalize.return_value = self.owner_email
        mock_get_job.return_value = self.job

        mock_list_applications.return_value = [
            self.application_1,
            self.application_2,
        ]

        def evaluation_side_effect(application_id):

            if application_id == 101:
                return [self.evaluation_1]

            if application_id == 102:
                return [self.evaluation_2]

            return []

        mock_list_evaluations.side_effect = evaluation_side_effect

        result = compare_candidates_for_owner(
            1,
            self.owner_email,
        )

        self.assertEqual(result.job_id, 1)
        self.assertEqual(result.job_title, "Python Developer")
        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(len(result.criteria_comparison), 2)
        self.assertFalse(result.approval_required)

        mock_list_applications.assert_called_once_with([1])

    # ------------------------------------------
    # TEST 9: LESS THAN TWO VALID CANDIDATES
    # ------------------------------------------

    @patch(
        "hireflow.services.comparison_service.applications.list_evaluations"
    )
    @patch(
        "hireflow.services.comparison_service.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.comparison_service.jobs.get_job_for_owner"
    )
    @patch(
        "hireflow.services.comparison_service.jobs.normalize_owner_email"
    )
    def test_comparison_requires_two_candidates(
        self,
        mock_normalize,
        mock_get_job,
        mock_list_applications,
        mock_list_evaluations,
    ):

        mock_normalize.return_value = self.owner_email
        mock_get_job.return_value = self.job

        mock_list_applications.return_value = [
            self.application_1,
        ]

        mock_list_evaluations.return_value = [
            self.evaluation_1,
        ]

        with self.assertRaises(WorkflowError):

            compare_candidates_for_owner(
                1,
                self.owner_email,
            )

    # ------------------------------------------
    # TEST 10: OLD REVISION EVALUATIONS EXCLUDED
    # ------------------------------------------

    @patch(
        "hireflow.services.comparison_service.applications.list_evaluations"
    )
    @patch(
        "hireflow.services.comparison_service.applications.list_applications_for_jobs"
    )
    @patch(
        "hireflow.services.comparison_service.jobs.get_job_for_owner"
    )
    @patch(
        "hireflow.services.comparison_service.jobs.normalize_owner_email"
    )
    def test_old_revision_evaluations_are_excluded(
        self,
        mock_normalize,
        mock_get_job,
        mock_list_applications,
        mock_list_evaluations,
    ):

        mock_normalize.return_value = self.owner_email
        mock_get_job.return_value = self.job

        mock_list_applications.return_value = [
            self.application_1,
            self.application_2,
        ]

        mock_list_evaluations.side_effect = [
            [self.evaluation_1],
            [
                {
                    "job_revision": 1,
                    "result_json": {
                        "assessments": [],
                    },
                }
            ],
        ]

        with self.assertRaises(WorkflowError):

            compare_candidates_for_owner(
                1,
                self.owner_email,
            )


if __name__ == "__main__":
    unittest.main()