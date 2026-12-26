import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hireflow.repositories import applications, jobs
from hireflow.schemas.resumes import WorkflowError


def sample_job(title="Backend Developer"):
    return {
        "title": title, "department": "Engineering", "location": "India",
        "work_mode": "Remote", "employment_type": "Full-time",
        "openings": 1, "experience": 2, "required_skills": "Python, SQL",
        "preferred_skills": "Docker",
        "description": "Build and maintain backend services.",
    }


class ApplicationOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        directory = Path(self.temp.name)
        self.patches = [
            patch.object(jobs, "DATA_DIR", directory),
            patch.object(jobs, "DATABASE_PATH", directory / "hireflow.db"),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)
        self.addCleanup(self.temp.cleanup)
        jobs.init_database()
        applications.init_applications()
        self.owner = "owner@example.com"
        self.other = "other@example.com"
        self.job_id = jobs.save_job_for_owner(sample_job(), self.owner)
        self.content = b"synthetic resume content"
        self.extraction = {"filename": "resume.pdf", "blocks": [], "warnings": []}

    def test_owner_can_upload_to_owned_draft(self):
        app_id, created = applications.add_application_for_owner(
            self.job_id, self.content, self.extraction, self.owner
        )
        self.assertTrue(created)
        item = applications.get_application_for_jobs(
            app_id, [self.job_id]
        )
        self.assertEqual(item["filename"], "resume.pdf")
        self.assertEqual(item["original"], self.content)

    def test_other_recruiter_cannot_upload_to_job(self):
        with self.assertRaises(WorkflowError):
            applications.add_application_for_owner(
                self.job_id, self.content, self.extraction, self.other
            )

    def test_duplicate_resume_is_not_duplicated(self):
        first = applications.add_application_for_owner(
            self.job_id, self.content, self.extraction, self.owner
        )
        second = applications.add_application_for_owner(
            self.job_id, self.content, self.extraction, self.owner
        )
        self.assertEqual(first[0], second[0])
        self.assertTrue(first[1])
        self.assertFalse(second[1])

    def test_application_list_is_scoped_by_authorized_job_ids(self):
        second_job = jobs.save_job_for_owner(sample_job("Data Analyst"), self.other)
        applications.add_application_for_owner(
            self.job_id, self.content, self.extraction, self.owner
        )
        applications.add_application_for_owner(
            second_job, b"other resume", self.extraction, self.other
        )
        visible = applications.list_applications_for_jobs([self.job_id])
        self.assertEqual(len(visible), 1)
        self.assertEqual(visible[0]["job_id"], self.job_id)


if __name__ == "__main__":
    unittest.main(verbosity=2)
