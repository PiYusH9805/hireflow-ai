
import unittest
from unittest.mock import patch
from uuid import uuid4

from hireflow.services.approval_service import (
    ApprovalServiceError,
    create_approval_request,
    get_my_approval,
    list_my_approvals,
    decide_my_approval,
)


OWNER = "recruiter@example.com"


class TestApprovalService(unittest.TestCase):

    @patch("hireflow.services.approval_service.create_approval")
    def test_create_approval_request(self, mock_create):
        mock_create.return_value = {
            "id": "approval-1",
            "status": "pending",
        }

        result = create_approval_request(
            action="screen_candidates",
            owner_email=OWNER,
            description="Screen Java Developer candidates",
            job_id=1,
        )

        self.assertEqual(result["status"], "pending")
        mock_create.assert_called_once()

    def test_create_approval_requires_owner(self):
        with self.assertRaises(ApprovalServiceError):
            create_approval_request(
                action="screen_candidates",
                owner_email="",
                description="Screen candidates",
            )

    def test_create_approval_requires_description(self):
        with self.assertRaises(ApprovalServiceError):
            create_approval_request(
                action="screen_candidates",
                owner_email=OWNER,
                description="",
            )

    @patch("hireflow.services.approval_service.get_approval_for_owner")
    def test_get_my_approval(self, mock_get):
        approval_id = uuid4()

        mock_get.return_value = {
            "id": str(approval_id),
            "status": "pending",
        }

        result = get_my_approval(approval_id, OWNER)

        self.assertEqual(result["status"], "pending")
        mock_get.assert_called_once_with(approval_id, OWNER)

    @patch("hireflow.services.approval_service.list_approvals_for_owner")
    def test_list_my_approvals(self, mock_list):
        mock_list.return_value = [
            {"id": "approval-1", "status": "pending"}
        ]

        result = list_my_approvals(
            owner_email=OWNER,
            status="pending",
            limit=10,
        )

        self.assertEqual(len(result), 1)
        mock_list.assert_called_once_with(
            OWNER,
            status="pending",
            limit=10,
        )

    def test_invalid_decision_is_rejected(self):
        with self.assertRaises(ApprovalServiceError):
            decide_my_approval(
                approval_id=uuid4(),
                decision="maybe",
                owner_email=OWNER,
            )

    @patch("hireflow.services.approval_service.decide_approval_for_owner")
    def test_approve_request(self, mock_decide):
        approval_id = uuid4()

        mock_decide.return_value = {
            "id": str(approval_id),
            "status": "approved",
        }

        result = decide_my_approval(
            approval_id=approval_id,
            decision="approved",
            owner_email=OWNER,
            comment="Approved by recruiter",
        )

        self.assertEqual(result["status"], "approved")
        mock_decide.assert_called_once()

    @patch("hireflow.services.approval_service.decide_approval_for_owner")
    def test_reject_request(self, mock_decide):
        approval_id = uuid4()

        mock_decide.return_value = {
            "id": str(approval_id),
            "status": "rejected",
        }

        result = decide_my_approval(
            approval_id=approval_id,
            decision="rejected",
            owner_email=OWNER,
            comment="Not approved",
        )

        self.assertEqual(result["status"], "rejected")
        mock_decide.assert_called_once()


if __name__ == "__main__":
    unittest.main()
