import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from hireflow.services.application_monitor import review_application_counts


class ApplicationMonitorTests(unittest.TestCase):
    def setUp(self):
        patcher = patch('hireflow.services.application_monitor.list_alerts', return_value=[])
        patcher.start()
        self.addCleanup(patcher.stop)
    @patch('hireflow.services.application_monitor.list_applications_for_jobs')
    @patch('hireflow.services.application_monitor.list_jobs_for_owner')
    def test_due_roles_are_owner_scoped_and_archived_roles_excluded(self, get_jobs, get_apps):
        get_jobs.return_value = [
            {'id': 1, 'title': 'Old role', 'status': 'Draft', 'created_at': '2026-01-01T00:00:00+00:00'},
            {'id': 2, 'title': 'New role', 'status': 'Draft', 'created_at': '2026-01-09T00:00:00+00:00'},
            {'id': 3, 'title': 'Archived', 'status': 'Archived', 'created_at': '2026-01-01T00:00:00+00:00'},
        ]
        get_apps.return_value = [{'job_id': 1}, {'job_id': 1}]
        report = review_application_counts('OWNER@example.com', now=datetime(2026, 1, 10, tzinfo=timezone.utc))
        get_jobs.assert_called_once_with('owner@example.com')
        get_apps.assert_called_once_with([1, 2])
        self.assertIn('Old role: 2 local application(s)', report)
        self.assertNotIn('New role:', report)
        self.assertNotIn('Archived:', report)
        self.assertIn('no notification was scheduled or sent', report)

    @patch('hireflow.services.application_monitor.list_applications_for_jobs', return_value=[])
    @patch('hireflow.services.application_monitor.list_jobs_for_owner')
    def test_invalid_date_does_not_invent_a_due_status(self, get_jobs, get_apps):
        get_jobs.return_value = [{'id': 4, 'title': 'Bad date', 'status': 'Draft', 'created_at': 'invalid'}]
        report = review_application_counts('owner@example.com', now=datetime(2026, 1, 10, tzinfo=timezone.utc))
        self.assertIn('invalid creation time', report)
        self.assertNotIn('Bad date:', report)
