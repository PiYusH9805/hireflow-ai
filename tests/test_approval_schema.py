
import unittest

from uuid import uuid4
from pydantic import ValidationError

from hireflow.schemas.approval import (
    ApprovalRequest,
    ApprovalDecision,
)


class TestApprovalSchema(unittest.TestCase):

    def test_create_approval_request(self):
        request = ApprovalRequest(
            action="send_email",
            recruiter_email="recruiter@example.com",
            description="Send interview invitation.",
        )

        self.assertEqual(request.status, "pending")
        self.assertEqual(request.action, "send_email")

    def test_approval_id_is_generated(self):
        request = ApprovalRequest(
            action="publish_job",
            recruiter_email="recruiter@example.com",
            description="Publish developer job.",
        )

        self.assertIsNotNone(request.approval_id)

    def test_invalid_job_id_rejected(self):
        with self.assertRaises(ValidationError):
            ApprovalRequest(
                action="publish_job",
                recruiter_email="recruiter@example.com",
                job_id=0,
                description="Publish job.",
            )

    def test_empty_action_rejected(self):
        with self.assertRaises(ValidationError):
            ApprovalRequest(
                action="",
                recruiter_email="recruiter@example.com",
                description="Publish job.",
            )

    def test_invalid_status_rejected(self):
        with self.assertRaises(ValidationError):
            ApprovalRequest(
                action="send_email",
                recruiter_email="recruiter@example.com",
                description="Send email.",
                status="completed",
            )

    def test_create_approval_decision(self):
        approval_id = uuid4()

        decision = ApprovalDecision(
            approval_id=approval_id,
            decision="approved",
            decided_by="recruiter@example.com",
        )

        self.assertEqual(decision.decision, "approved")
        self.assertEqual(decision.approval_id, approval_id)

    def test_rejection_decision(self):
        decision = ApprovalDecision(
            approval_id=uuid4(),
            decision="rejected",
            decided_by="recruiter@example.com",
            comment="Please review the email.",
        )

        self.assertEqual(decision.decision, "rejected")

    def test_invalid_decision_rejected(self):
        with self.assertRaises(ValidationError):
            ApprovalDecision(
                approval_id=uuid4(),
                decision="pending",
                decided_by="recruiter@example.com",
            )

    def test_extra_fields_rejected(self):
        with self.assertRaises(ValidationError):
            ApprovalRequest(
                action="send_email",
                recruiter_email="recruiter@example.com",
                description="Send email.",
                unauthorized=True,
            )


if __name__ == "__main__":
    unittest.main()
