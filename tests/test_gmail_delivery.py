import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from hireflow.repositories import jobs
from hireflow.schemas.resumes import WorkflowError
from hireflow.services import gmail_delivery as gmail


class GmailDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        for key, value in [('DATA_DIR', root), ('DATABASE_PATH', root / 'test.db')]:
            patcher = patch.object(jobs, key, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.owner = 'owner@example.com'
        self.key = gmail.create_draft(self.owner, 'candidate@example.com', 'Interview', 'Hello candidate.')

    def test_explicit_approval_and_exact_account_required(self):
        sender = Mock(account='other@example.com')
        with self.assertRaises(WorkflowError):
            gmail.send_draft(self.key, self.owner, sender=sender)
        with self.assertRaises(WorkflowError):
            gmail.send_draft(self.key, self.owner, approved=True, sender=sender)
        sender.send.assert_not_called()
        self.assertEqual(gmail.get_draft(self.key, self.owner)['status'], 'Draft')

    def test_accepted_send_is_not_repeated(self):
        sender = Mock(account=self.owner)
        sender.send.return_value = {'id': 'gmail-message-id'}
        self.assertEqual(gmail.send_draft(self.key, self.owner, approved=True, sender=sender), 'gmail-message-id')
        with self.assertRaises(WorkflowError):
            gmail.send_draft(self.key, self.owner, approved=True, sender=sender)
        sender.send.assert_called_once()
        self.assertEqual(gmail.get_draft(self.key, self.owner)['status'], 'Sent')

    def test_ambiguous_failure_blocks_retry_and_other_owner(self):
        sender = Mock(account=self.owner)
        sender.send.side_effect = TimeoutError()
        with self.assertRaises(WorkflowError):
            gmail.send_draft(self.key, self.owner, approved=True, sender=sender)
        self.assertEqual(gmail.get_draft(self.key, self.owner)['status'], 'Uncertain')
        with self.assertRaises(WorkflowError):
            gmail.send_draft(self.key, self.owner, approved=True, sender=sender)
        with self.assertRaises(WorkflowError):
            gmail.get_draft(self.key, 'other@example.com')
        self.assertEqual(gmail.list_outbox('other@example.com'), [])
        sender.send.assert_called_once()

    def test_bad_header_and_placeholder_rejected(self):
        with self.assertRaises(WorkflowError):
            gmail.create_draft(self.owner, 'candidate@example.com', 'Hello\nBcc: other@example.com', 'Body')
        with self.assertRaises(WorkflowError):
            gmail.create_draft(self.owner, 'candidate@example.com', 'Hello', 'Hello [Candidate name]')
