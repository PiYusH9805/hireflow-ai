import unittest

from hireflow.services.session_security import reset_recruiter_session


class SessionSecurityTests(unittest.TestCase):
    def test_account_change_clears_all_state_including_dynamic_widget_keys(self):
        session = {
            '_hireflow_authenticated_owner': 'first@example.com',
            'page': 'Recruiter email',
            'gmail_compose_body': 'private draft',
            'gmail_approve_abc123': True,
            'approve_slot_123': True,
            'voice_recording_2': b'private recording',
            'future_feature_private_value': 'private',
        }
        self.assertTrue(reset_recruiter_session(session, ' Second@Example.com '))
        self.assertEqual(session, {'_hireflow_authenticated_owner': 'second@example.com'})

    def test_same_normalized_identity_keeps_session(self):
        session = {'_hireflow_authenticated_owner': 'owner@example.com', 'draft': 'keep'}
        self.assertFalse(reset_recruiter_session(session, 'OWNER@example.com'))
        self.assertEqual(session['draft'], 'keep')

    def test_first_identity_does_not_inherit_unbound_data(self):
        session = {'gmail_handoff': {'body': 'old data'}}
        self.assertTrue(reset_recruiter_session(session, 'owner@example.com'))
        self.assertEqual(session, {'_hireflow_authenticated_owner': 'owner@example.com'})

    def test_invalid_identity_does_not_change_session(self):
        session = {'draft': 'keep'}
        with self.assertRaises(ValueError):
            reset_recruiter_session(session, '')
        self.assertEqual(session, {'draft': 'keep'})


class SessionSecurityAppTests(unittest.TestCase):
    def test_account_change_resets_page_and_private_widget_state(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        from hireflow.repositories import jobs

        project = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with patch.object(jobs, 'DATA_DIR', path), patch.object(jobs, 'DATABASE_PATH', path / 'test.db'):
                app = AppTest.from_file(str(project / 'app.py'), default_timeout=20)
                app.session_state['_hireflow_authenticated_owner'] = 'previous@example.com'
                app.session_state['page'] = 'Recruiter email'
                app.session_state['gmail_compose_body'] = 'previous private draft'
                app.session_state['approve_slot_example'] = True
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual(app.sidebar.radio[0].value, 'Overview')
                self.assertEqual(app.session_state['_hireflow_authenticated_owner'], 'test@example.com')
                with self.assertRaises(KeyError):
                    _ = app.session_state['gmail_compose_body']
                with self.assertRaises(KeyError):
                    _ = app.session_state['approve_slot_example']
