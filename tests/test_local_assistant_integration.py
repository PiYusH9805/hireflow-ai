import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from hireflow.repositories import jobs, applications
from hireflow.workflows.assistant_workflow import run_assistant_workflow


class LocalAssistantIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_local_report_and_monitor_use_only_owner_data_without_model(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with patch.object(jobs, 'DATA_DIR', path), patch.object(jobs, 'DATABASE_PATH', path / 'data.db'):
                jobs.init_database()
                applications.init_applications()
                values = dict(title='Owned role', department='Engineering', location='India',
                    work_mode='Remote', employment_type='Full-time', openings=1, experience=1,
                    required_skills='Python', preferred_skills='', description='Build reliable services.')
                owned = jobs.save_job_for_owner(values, 'owner@example.com')
                values['title'] = 'Private other role'
                other = jobs.save_job_for_owner(values, 'other@example.com')
                applications.add_application_for_owner(owned, b'owner synthetic', {'filename': 'owner.txt'}, 'owner@example.com')
                applications.add_application_for_owner(other, b'other synthetic', {'filename': 'other.txt'}, 'other@example.com')
                with jobs.connection() as db:
                    db.execute('UPDATE jobs SET created_at=? WHERE id=?', ('2020-01-01T00:00:00+00:00', owned))
                with patch('hireflow.services.intent_router.create_intent_model') as model:
                    report = await run_assistant_workflow('Show hiring report', owner_email='owner@example.com')
                    monitor = await run_assistant_workflow('Check jobs for seven-day application review', owner_email='owner@example.com')
                    model.assert_not_called()
                self.assertTrue(report.success)
                self.assertIn('Total jobs: 1', report.message)
                self.assertIn('Owned role [Draft]: 1 local application(s)', report.message)
                self.assertNotIn('Private other role', report.message)
                self.assertIn('Uploaded: 1', report.message)
                self.assertIn('Owned role', monitor.message)
                self.assertNotIn('Private other role', monitor.message)
