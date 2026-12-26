import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from hireflow.repositories import jobs


class GmailUITests(unittest.TestCase):
    def test_empty_inbox_never_sends(self):
        def page():
            from hireflow.ui.gmail import gmail_page
            gmail_page('owner@example.com')

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(jobs, 'DATA_DIR', root), patch.object(jobs, 'DATABASE_PATH', root / 'test.db'), \
                 patch('hireflow.ui.gmail.gmail_account', return_value=None), \
                 patch('hireflow.ui.gmail.send_draft') as send:
                app = AppTest.from_function(page, default_timeout=20).run()
                self.assertFalse(app.exception)
                self.assertTrue(any('Connect' in message.value for message in app.info))
                send.assert_not_called()
