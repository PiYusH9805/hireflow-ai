
import unittest

import tempfile

from pathlib import Path
from unittest.mock import patch

from hireflow.repositories import jobs


class TestJobOwnership(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.temp_path = Path(self.temp_dir.name)

        self.data_patch = patch.object(
            jobs,
            "DATA_DIR",
            self.temp_path,
        )

        self.database_patch = patch.object(
            jobs,
            "DATABASE_PATH",
            self.temp_path / "hireflow_test.db",
        )

        self.data_patch.start()
        self.database_patch.start()

        jobs.init_database()

        self.values = {
            "title": "Python Developer",
            "department": "Engineering",
            "location": "Remote within India",
            "work_mode": "Remote",
            "employment_type": "Full-time",
            "openings": 2,
            "experience": 2,
            "required_skills": "Python, FastAPI, SQL",
            "preferred_skills": "Azure",
            "description": (
                "Develop and maintain Python backend applications."
            ),
        }

        self.recruiter_a = "recruiter_a@example.com"
        self.recruiter_b = "recruiter_b@example.com"

    def tearDown(self):

        self.database_patch.stop()
        self.data_patch.stop()

        self.temp_dir.cleanup()

    def test_save_job_records_owner(self):

        job_id = jobs.save_job_for_owner(
            self.values,
            self.recruiter_a,
        )

        result = jobs.get_job_for_owner(
            job_id,
            self.recruiter_a,
        )

        self.assertIsNotNone(result)

        self.assertEqual(
            result["owner_email"],
            self.recruiter_a,
        )

        self.assertEqual(
            result["status"],
            "Draft",
        )

    def test_other_recruiter_cannot_view_job(self):

        job_id = jobs.save_job_for_owner(
            self.values,
            self.recruiter_a,
        )

        result = jobs.get_job_for_owner(
            job_id,
            self.recruiter_b,
        )

        self.assertIsNone(result)

    def test_job_list_is_owner_scoped(self):

        jobs.save_job_for_owner(
            self.values,
            self.recruiter_a,
        )

        result_a = jobs.list_jobs_for_owner(
            self.recruiter_a,
        )

        result_b = jobs.list_jobs_for_owner(
            self.recruiter_b,
        )

        self.assertEqual(len(result_a), 1)
        self.assertEqual(len(result_b), 0)

    def test_other_recruiter_cannot_update_job(self):

        job_id = jobs.save_job_for_owner(
            self.values,
            self.recruiter_a,
        )

        with self.assertRaises(ValueError):

            jobs.save_job_for_owner(
                self.values,
                self.recruiter_b,
                job_id=job_id,
                revision=1,
            )

    def test_other_recruiter_cannot_archive_job(self):

        job_id = jobs.save_job_for_owner(
            self.values,
            self.recruiter_a,
        )

        with self.assertRaises(ValueError):

            jobs.change_status_for_owner(
                job_id,
                revision=1,
                status="Archived",
                owner_email=self.recruiter_b,
            )

    def test_owner_can_archive_job(self):

        job_id = jobs.save_job_for_owner(
            self.values,
            self.recruiter_a,
        )

        jobs.change_status_for_owner(
            job_id,
            revision=1,
            status="Archived",
            owner_email=self.recruiter_a,
        )

        result = jobs.get_job_for_owner(
            job_id,
            self.recruiter_a,
        )

        self.assertEqual(
            result["status"],
            "Archived",
        )

    def test_owner_email_is_normalized(self):

        job_id = jobs.save_job_for_owner(
            self.values,
            "  RECRUITER_A@EXAMPLE.COM  ",
        )

        result = jobs.get_job_for_owner(
            job_id,
            self.recruiter_a,
        )

        self.assertIsNotNone(result)

    def test_missing_owner_is_rejected(self):

        with self.assertRaises(ValueError):

            jobs.save_job_for_owner(
                self.values,
                "",
            )


if __name__ == "__main__":
    unittest.main()
