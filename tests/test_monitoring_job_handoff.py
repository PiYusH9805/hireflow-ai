import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from hireflow.repositories import applications, jobs, monitoring


class MonitoringJobHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        for name, value in [('DATA_DIR', directory), ('DATABASE_PATH', directory / 'test.db')]:
            patcher = patch.object(jobs, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        jobs.init_database()
        applications.init_applications()
        values = dict(title='Python role', department='Engineering', location='India',
                      work_mode='Remote', employment_type='Full-time', openings=1,
                      experience=1, required_skills='Python', preferred_skills='',
                      description='Build and maintain Python applications.')
        self.job_id = jobs.save_job_for_owner(values, 'owner@example.com')
        values['title'] = 'Different role'
        jobs.save_job_for_owner(values, 'owner@example.com')
        with jobs.connection() as db:
            db.execute('UPDATE jobs SET created_at=? WHERE id=?', ('2020-01-01T00:00:00+00:00', self.job_id))
        monitoring.collect_due_alerts('owner@example.com')

    def test_alert_opens_same_owned_job_without_changing_it(self):
        def page():
            import streamlit as st
            from hireflow.ui.overview import monitoring_panel
            from hireflow.ui.jobs import manage_jobs
            from hireflow.repositories.jobs import list_jobs_for_owner
            if st.session_state.get('next_page') == 'Manage jobs':
                manage_jobs(list_jobs_for_owner('owner@example.com'), 'owner@example.com')
            else:
                monitoring_panel('owner@example.com')

        app = AppTest.from_function(page, default_timeout=20)
        app.session_state['jobs_filter_query'] = 'old unrelated filter'
        app.session_state['jobs_filter_status'] = 'Archived'
        app.run()
        alert = monitoring.list_alerts('owner@example.com')[0]
        app.button(key=f"review_alert_{self.job_id}_{alert['cycle']}").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key='selected_job').value, self.job_id)
        self.assertEqual(app.text_input(key='jobs_filter_query').value, '')
        job = jobs.get_job_for_owner(self.job_id, 'owner@example.com')
        self.assertEqual(job['revision'], 1)
        self.assertEqual(job['description'], 'Build and maintain Python applications.')

    def test_archived_role_does_not_open_edit_handoff(self):
        def page():
            from hireflow.ui.overview import monitoring_panel
            monitoring_panel('owner@example.com')

        alert = monitoring.list_alerts('owner@example.com')[0]
        jobs.change_status_for_owner(self.job_id, 1, 'Archived', 'owner@example.com')
        app = AppTest.from_function(page, default_timeout=20).run()
        app.button(key=f"review_alert_{self.job_id}_{alert['cycle']}").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any('archived' in warning.value for warning in app.warning))
        with self.assertRaises(KeyError):
            _ = app.session_state['next_page']
