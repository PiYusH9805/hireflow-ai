
import unittest

from hireflow.services.action_policy import (
    ActionPolicyError,
    get_action_policy,
    requires_approval,
)


class TestActionPolicy(unittest.TestCase):

    def test_send_email_requires_approval(self):
        self.assertTrue(requires_approval("send_email"))

    def test_publish_job_requires_approval(self):
        self.assertTrue(requires_approval("publish_job"))

    def test_screening_requires_approval(self):
        self.assertTrue(requires_approval("screen_candidates"))

    def test_scheduling_requires_approval(self):
        self.assertTrue(requires_approval("schedule_interview"))

    def test_draft_email_does_not_require_approval(self):
        self.assertFalse(requires_approval("draft_email"))

    def test_list_jobs_does_not_require_approval(self):
        self.assertFalse(requires_approval("list_jobs"))

    def test_comparison_does_not_require_approval(self):
        self.assertFalse(requires_approval("compare_candidates"))

    def test_action_name_is_case_insensitive(self):
        self.assertTrue(requires_approval("SEND_EMAIL"))

    def test_unknown_action_is_rejected(self):
        with self.assertRaises(ActionPolicyError):
            requires_approval("delete_database")

    def test_empty_action_is_rejected(self):
        with self.assertRaises(ActionPolicyError):
            requires_approval("")

    def test_policy_contains_reason(self):
        policy = get_action_policy("send_email")

        self.assertTrue(policy.approval_required)
        self.assertIn("approve", policy.reason.lower())


if __name__ == "__main__":
    unittest.main()

