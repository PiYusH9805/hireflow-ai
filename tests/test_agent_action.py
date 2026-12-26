
import unittest

from pydantic import ValidationError

from hireflow.schemas.agent_action import (
    AgentActionRequest,
    AgentActionResult,
)


class TestAgentActionSchema(unittest.TestCase):

    def test_valid_screening_request(self):
        request = AgentActionRequest(
            action="screen_candidates",
            job_id=10,
        )

        self.assertEqual(request.job_id, 10)
        self.assertEqual(request.action, "screen_candidates")

    def test_valid_comparison_request(self):
        request = AgentActionRequest(
            action="compare_candidates",
            job_id=10,
            candidate_ids=[1, 2],
        )

        self.assertEqual(request.candidate_ids, [1, 2])

    def test_invalid_action_is_rejected(self):
        with self.assertRaises(ValidationError):
            AgentActionRequest(action="delete_everything")

    def test_invalid_job_id_is_rejected(self):
        with self.assertRaises(ValidationError):
            AgentActionRequest(
                action="screen_candidates",
                job_id=0,
            )

    def test_invalid_application_id_is_rejected(self):
        with self.assertRaises(ValidationError):
            AgentActionRequest(
                action="screen_candidates",
                application_id=-1,
            )

    def test_unknown_fields_are_rejected(self):
        with self.assertRaises(ValidationError):
            AgentActionRequest(
                action="list_jobs",
                unknown_field="invalid",
            )

    def test_default_approval_required(self):
        request = AgentActionRequest(action="send_email")

        self.assertTrue(request.approval_required)

    def test_valid_action_result(self):
        result = AgentActionResult(
            action="screen_candidates",
            success=True,
            message="Screening completed.",
            data={"attempted": 5},
        )

        self.assertTrue(result.success)
        self.assertEqual(result.data["attempted"], 5)

    def test_invalid_result_message(self):
        with self.assertRaises(ValidationError):
            AgentActionResult(
                action="list_jobs",
                success=True,
                message="",
            )

    def test_default_result_approval(self):
        result = AgentActionResult(
            action="send_email",
            success=True,
            message="Email is ready.",
        )

        self.assertTrue(result.approval_required)


if __name__ == "__main__":
    unittest.main()
