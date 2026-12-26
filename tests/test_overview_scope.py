import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest


class OverviewScopeTests(unittest.TestCase):
    def test_dashboard_queries_only_supplied_owned_job_ids(self):
        def page():
            from hireflow.ui.overview import overview
            overview([{'id': 7, 'status': 'Draft'}])

        with patch('hireflow.ui.overview.list_applications_for_jobs', return_value=[]) as query:
            app = AppTest.from_function(page, default_timeout=20).run()
        self.assertFalse(app.exception)
        query.assert_called_once_with([7])
