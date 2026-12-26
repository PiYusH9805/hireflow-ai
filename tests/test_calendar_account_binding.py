import unittest
from unittest.mock import patch, Mock
from datetime import date, time
from hireflow.workflows.scheduling import find_slots, book_slot, reconcile_booking
from hireflow.schemas.resumes import WorkflowError


class CalendarAccountBindingTests(unittest.TestCase):
    def test_slot_discovery_rejects_foreign_calendar_before_network(self):
        client = Mock(account='other@example.com')
        plan = {'logistics': {'duration': 45}}
        with patch('hireflow.workflows.scheduling.scheduling.get_plan_for_owner', return_value=plan), \
             patch('hireflow.workflows.scheduling.validate_window', return_value=(1, 2)):
            with self.assertRaises(WorkflowError):
                find_slots(1, 'candidate@example.com', date(2030, 1, 1), 1,
                           time(9), time(17), 'Asia/Kolkata', [0],
                           calendar=client, owner_email='owner@example.com')
        client.busy.assert_not_called()

    def test_booking_and_recovery_reject_foreign_calendar(self):
        client = Mock(account='other@example.com')
        proposal = {'status': 'Draft', 'plan_id': 1}
        with patch('hireflow.workflows.scheduling.scheduling.get_proposal_for_owner', return_value=proposal), \
             patch('hireflow.workflows.scheduling.scheduling.get_plan'):
            with self.assertRaises(WorkflowError):
                book_slot('abc', approved=True, calendar=client, owner_email='owner@example.com')
        proposal['status'] = 'Uncertain'
        with patch('hireflow.workflows.scheduling.scheduling.get_proposal_for_owner', return_value=proposal):
            with self.assertRaises(WorkflowError):
                reconcile_booking('abc', calendar=client, owner_email='owner@example.com')
        client.busy.assert_not_called()
        client.get_event.assert_not_called()
        client.insert_event.assert_not_called()
