
import unittest

from hireflow.workflows.assistant_workflow import (
    format_job_list,
)


class TestJobListFormatting(unittest.TestCase):

    def test_mcp_result_wrapper(self):

        data = {
            "result": [
                {
                    "job_id": 1,
                    "title": "Python Developer",
                    "status": "Draft",
                    "location": "Remote within India",
                }
            ]
        }

        result = format_job_list(data)

        self.assertIn("Python Developer", result)
        self.assertIn("Job ID: 1", result)
        self.assertIn("Status: Draft", result)

    def test_empty_result(self):

        result = format_job_list({
            "result": []
        })

        self.assertIn("No matching jobs", result)

    def test_multiple_jobs(self):

        data = {
            "result": [
                {
                    "job_id": 1,
                    "title": "Python Developer",
                    "status": "Draft",
                },
                {
                    "job_id": 2,
                    "title": "Java Developer",
                    "status": "Active",
                },
            ]
        }

        result = format_job_list(data)

        self.assertIn("2 job(s)", result)
        self.assertIn("Python Developer", result)
        self.assertIn("Java Developer", result)


if __name__ == "__main__":
    unittest.main()
