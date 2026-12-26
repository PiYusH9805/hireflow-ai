import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from hireflow.repositories import jobs, applications, monitoring


class MonitoringDashboardTests(unittest.TestCase):
    def test_review_button_persists_only_signed_in_recruiters_alerts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with patch.object(jobs, 'DATA_DIR', path), patch.object(jobs, 'DATABASE_PATH', path / 'test.db'):
                jobs.init_database()
                applications.init_applications()
                values = dict(title='Owner role', department='Engineering', location='India',
                              work_mode='Remote', employment_type='Full-time', openings=1,
                              experience=1, required_skills='Python', preferred_skills='',
                              description='Build and maintain Python applications.')
                owner_job = jobs.save_job_for_owner(values, 'owner@example.com')
                values['title'] = 'Other recruiter role'
                other_job = jobs.save_job_for_owner(values, 'other@example.com')
                with jobs.connection() as db:
                    db.execute('UPDATE jobs SET created_at=? WHERE id IN (?, ?)',
                               ('2020-01-01T00:00:00+00:00', owner_job, other_job))

                def page():
                    from hireflow.ui.overview import monitoring_panel
                    monitoring_panel('owner@example.com')

                app = AppTest.from_function(page, default_timeout=20).run()
                self.assertFalse(app.exception)
                self.assertEqual(monitoring.list_alerts('owner@example.com'), [])
                app.button(key='check_application_reviews').click().run()
                self.assertFalse(app.exception)
                self.assertEqual([x['job_id'] for x in monitoring.list_alerts('owner@example.com')], [owner_job])
                self.assertEqual(monitoring.list_alerts('other@example.com'), [])
                self.assertTrue(any('1 new local review' in x.value for x in app.success))
                self.assertTrue(any('Owner role' in x.value for x in app.markdown))
                app.button(key='check_application_reviews').click().run()
                self.assertTrue(any('0 new local review' in x.value for x in app.success))
                self.assertEqual(len(monitoring.list_alerts('owner@example.com')), 1)


if __name__ == '__main__':
    unittest.main()
