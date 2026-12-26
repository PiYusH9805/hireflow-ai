import unittest
from unittest.mock import patch
from hireflow.services.hiring_report import generate_hiring_report


class HiringReportTests(unittest.TestCase):
    @patch('hireflow.services.hiring_report.list_applications_for_jobs')
    @patch('hireflow.services.hiring_report.list_jobs_for_owner')
    def test_summary_is_scoped_to_recruiter_jobs(self, get_jobs, get_apps):
        get_jobs.return_value = [{'id': 5, 'title': 'Python Developer', 'status': 'Draft'}, {'id': 6, 'title': 'Analyst', 'status': 'Archived'}]
        get_apps.return_value = [{'job_id': 5, 'processing_status': 'Uploaded'}, {'job_id': 5, 'processing_status': 'Uploaded'}]
        report = generate_hiring_report('Owner@Example.com')
        get_jobs.assert_called_once_with('owner@example.com')
        get_apps.assert_called_once_with([5, 6])
        self.assertIn('Total jobs: 2', report)
        self.assertIn('Uploaded: 2', report)
        self.assertIn('Job #5 · Python Developer [Draft]: 2 local application(s).', report)
        self.assertIn('Job #6 · Analyst [Archived]: 0 local application(s).', report)
        self.assertIn('Processing: Uploaded: 2.', report)

    @patch('hireflow.services.hiring_report.list_applications_for_jobs', return_value=[])
    @patch('hireflow.services.hiring_report.list_jobs_for_owner', return_value=[])
    def test_empty_workspace_is_clear(self, get_jobs, get_apps):
        report = generate_hiring_report('owner@example.com')
        self.assertIn('No jobs in this workspace yet.', report)
        self.assertIn('No applications yet.', report)
        get_apps.assert_called_once_with([])
