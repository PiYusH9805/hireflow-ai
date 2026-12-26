
"""
HireFlow AI - Approval Repository Tests
"""

import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from hireflow.schemas.approval import (
    ApprovalRequest,
    ApprovalDecision,
)
from hireflow.repositories import approvals


class TestApprovalRepository(unittest.TestCase):

    def setUp(self):
        self.owner = "recruiter@example.com"

        self.request = ApprovalRequest(
            action="send_email",
            recruiter_email=self.owner,
            job_id=10,
            description="Send interview invitation.",
        )

        self.mock_connection = MagicMock()
        self.mock_db = self.mock_connection.__enter__.return_value

        # The approval references job #10. Mock the owner-check query
        # while leaving all other SQL calls controlled by execute.return_value.
        self.execute_result = self.mock_db.execute.return_value

        def execute_side_effect(sql, params=()):
            if "SELECT id FROM jobs" in sql:
                result = MagicMock()
                result.fetchone.return_value = {"id": 10}
                return result
            if "SELECT a.id, a.job_id" in sql:
                result = MagicMock()
                result.fetchone.return_value = {"id": 20, "job_id": 10}
                return result
            return self.execute_result

        self.mock_db.execute.side_effect = execute_side_effect

    def test_create_approval_success(self):
        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            result = approvals.create_approval(
                self.request,
                self.owner,
            )

        self.assertEqual(result.status, "pending")
        self.assertEqual(
            result.recruiter_email,
            self.owner,
        )
        self.assertEqual(self.mock_db.execute.call_count, 2)

    def test_create_approval_wrong_owner_rejected(self):
        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            with self.assertRaises(
                approvals.ApprovalRepositoryError
            ):
                approvals.create_approval(
                    self.request,
                    "other@example.com",
                )

        self.mock_db.execute.assert_not_called()

    def test_get_approval_for_owner(self):
        self.mock_db.execute.return_value.fetchone.return_value = {
            "approval_id": str(self.request.approval_id),
            "status": "pending",
        }

        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            result = approvals.get_approval_for_owner(
                str(self.request.approval_id),
                self.owner,
            )

        self.assertEqual(result["status"], "pending")

    def test_missing_approval_returns_none(self):
        self.mock_db.execute.return_value.fetchone.return_value = None

        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            result = approvals.get_approval_for_owner(
                str(uuid4()),
                self.owner,
            )

        self.assertIsNone(result)

    def test_list_approvals_for_owner(self):
        self.mock_db.execute.return_value.fetchall.return_value = [
            {"status": "pending"},
            {"status": "pending"},
        ]

        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            result = approvals.list_approvals_for_owner(
                self.owner,
                status="pending",
            )

        self.assertEqual(len(result), 2)

    def test_invalid_status_rejected(self):
        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            with self.assertRaises(
                approvals.ApprovalRepositoryError
            ):
                approvals.list_approvals_for_owner(
                    self.owner,
                    status="completed",
                )

        self.mock_db.execute.assert_not_called()

    def test_invalid_limit_rejected(self):
        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            with self.assertRaises(
                approvals.ApprovalRepositoryError
            ):
                approvals.list_approvals_for_owner(
                    self.owner,
                    limit=1000,
                )

        self.mock_db.execute.assert_not_called()

    def test_approval_decision_wrong_owner_rejected(self):
        decision = ApprovalDecision(
            approval_id=self.request.approval_id,
            decision="approved",
            decided_by="other@example.com",
        )

        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            with self.assertRaises(
                approvals.ApprovalRepositoryError
            ):
                approvals.decide_approval_for_owner(
                    str(self.request.approval_id),
                    decision,
                    self.owner,
                )

        self.mock_db.execute.assert_not_called()

    def test_approval_id_mismatch_rejected(self):
        decision = ApprovalDecision(
            approval_id=uuid4(),
            decision="approved",
            decided_by=self.owner,
        )

        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            with self.assertRaises(
                approvals.ApprovalRepositoryError
            ):
                approvals.decide_approval_for_owner(
                    str(self.request.approval_id),
                    decision,
                    self.owner,
                )

        self.mock_db.execute.assert_not_called()

    def test_approval_not_found_or_already_decided(self):
        self.mock_db.execute.return_value.rowcount = 0

        decision = ApprovalDecision(
            approval_id=self.request.approval_id,
            decision="approved",
            decided_by=self.owner,
        )

        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            with self.assertRaises(
                approvals.ApprovalRepositoryError
            ):
                approvals.decide_approval_for_owner(
                    str(self.request.approval_id),
                    decision,
                    self.owner,
                )

    def test_pending_approval_count(self):
        self.mock_db.execute.return_value.fetchone.return_value = {
            "total": 3
        }

        with patch.object(
            approvals,
            "connection",
            return_value=self.mock_connection,
        ):
            result = approvals.get_pending_approval_count(
                self.owner
            )

        self.assertEqual(result, 3)


if __name__ == "__main__":
    unittest.main()
