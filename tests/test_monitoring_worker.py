import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from hireflow.repositories import jobs, applications, monitoring


class MonitoringWorkerTests(unittest.TestCase):
    def test_idempotency_and_owner_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with patch.object(jobs, 'DATA_DIR', path), patch.object(jobs, 'DATABASE_PATH', path / 'test.db'):
                jobs.init_database()
                applications.init_applications()
                values = dict(title='Role', department='Engineering', location='India',
                    work_mode='Remote', employment_type='Full-time', openings=1,
                    experience=1, required_skills='Python', preferred_skills='',
                    description='Build and maintain Python applications.')
                first = jobs.save_job_for_owner(values, 'owner@example.com')
                second = jobs.save_job_for_owner(values, 'other@example.com')
                with jobs.connection() as db:
                    db.execute('UPDATE jobs SET created_at=? WHERE id IN (?, ?)',
                               ('2026-01-01T00:00:00+00:00', first, second))
                now = datetime(2026, 1, 9, tzinfo=timezone.utc)
                self.assertEqual(monitoring.collect_due_alerts('owner@example.com', now=now), 1)
                self.assertEqual(monitoring.collect_due_alerts('owner@example.com', now=now), 0)
                self.assertEqual(len(monitoring.list_alerts('owner@example.com')), 1)
                self.assertEqual(monitoring.list_alerts('other@example.com'), [])
                self.assertEqual(monitoring.collect_due_alerts('owner@example.com', now=datetime(2026, 1, 16, tzinfo=timezone.utc)), 1)
