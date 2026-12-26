"""Real SQLite integration tests for recruiter-owned approvals."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hireflow.repositories import applications, approvals, jobs
from hireflow.schemas.approval import ApprovalRequest
from hireflow.schemas.resumes import WorkflowError
from hireflow.services.approval_service import (
    create_approval_request,
    decide_my_approval,
    list_my_approvals,
)


def _job(title="Integration Test Engineer"):
    return {
        "title": title,
        "department": "Engineering",
        "location": "India",
        "work_mode": "Remote",
        "employment_type": "Full-time",
        "openings": 1,
        "experience": 2,
        "required_skills": "Python, SQL",
        "preferred_skills": "Docker",
        "description": "Build reliable application services.",
    }


class ApprovalIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        data_dir = Path(self.temp.name)
        self.patches = [
            patch.object(jobs, "DATA_DIR", data_dir),
            patch.object(jobs, "DATABASE_PATH", data_dir / "hireflow.db"),
        ]
        for patcher in self.patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self.temp.cleanup)

        jobs.init_database()
        applications.init_applications()
        approvals.init_approvals()
        self.owner = "owner@example.com"
        self.other = "other@example.com"
        self.job_id = jobs.save_job_for_owner(_job(), self.owner)
        self.other_job_id = jobs.save_job_for_owner(_job("Other Role"), self.other)
        self.application_id, _ = applications.add_application_for_owner(
            self.job_id,
            b"synthetic resume for approval integration",
            {"filename": "candidate.pdf", "blocks": [], "warnings": []},
            self.owner,
        )

    def test_service_create_and_approve_real_sqlite_record(self):
        pending = create_approval_request(
            action="screen_candidates",
            owner_email=self.owner,
            description="Analyse uploaded resumes for the owned job.",
            job_id=self.job_id,
            application_id=self.application_id,
        )
        self.assertEqual(pending.status, "pending")

        decided = decide_my_approval(
            approval_id=pending.approval_id,
            decision="approved",
            owner_email=self.owner,
            comment="Reviewed the request.",
        )
        self.assertEqual(decided["status"], "approved")
        self.assertEqual(decided["decided_by"], self.owner)

        records = list_my_approvals(self.owner, status="approved")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["approval_id"], str(pending.approval_id))

    def test_cannot_create_approval_for_another_recruiters_job(self):
        request = ApprovalRequest(
            action="screen_candidates",
            recruiter_email=self.owner,
            job_id=self.other_job_id,
            description="Attempted cross-owner approval.",
        )
        with self.assertRaises(approvals.ApprovalRepositoryError):
            approvals.create_approval(request, self.owner)

    def test_cannot_create_approval_for_another_recruiters_application(self):
        other_application_id, _ = applications.add_application_for_owner(
            self.other_job_id,
            b"other recruiter's synthetic resume",
            {"filename": "other.pdf", "blocks": [], "warnings": []},
            self.other,
        )
        request = ApprovalRequest(
            action="screen_candidates",
            recruiter_email=self.owner,
            application_id=other_application_id,
            description="Attempted cross-owner application approval.",
        )
        with self.assertRaises(approvals.ApprovalRepositoryError):
            approvals.create_approval(request, self.owner)

    def test_application_must_match_selected_job(self):
        request = ApprovalRequest(
            action="screen_candidates",
            recruiter_email=self.owner,
            job_id=self.other_job_id,
            application_id=self.application_id,
            description="Mismatched application and job.",
        )
        with self.assertRaises(approvals.ApprovalRepositoryError):
            approvals.create_approval(request, self.owner)


if __name__ == "__main__":
    unittest.main(verbosity=2)
