import unittest
from datetime import date, datetime, time, timedelta
from unittest.mock import patch
from hireflow.agents.scheduling_agent import suggest_slots, local_instant
from hireflow.repositories import scheduling, interviews, applications
from hireflow.schemas.scheduling import UTC, zone, email
from hireflow.schemas.resumes import WorkflowError
from hireflow.workflows.scheduling import find_slots, book_slot, reconcile_booking
from hireflow.services.google_calendar import GoogleCalendar
import test_interviews as interview_tests
from test_interviews import sample_plan
from hireflow.workflows.interview import create_interview

NOW = datetime(2027,1,4,0,0,tzinfo=UTC)


class FakeCalendar:
    account = 'recruiter@example.com'
    def __init__(self):
        self.intervals=[]; self.events={}; self.inserts=0; self.reads=0; self.lose_response=False
    def busy(self,*args):
        self.reads+=1
        return self.intervals
    def insert_event(self,payload):
        self.inserts+=1
        event={**payload,'status':'confirmed','htmlLink':'https://www.google.com/calendar/event?test'}
        self.events[payload['id']]=event
        if self.lose_response:raise TimeoutError()
        return event
    def get_event(self,key):return self.events.get(key)
    def close(self):pass


class SlotTests(unittest.TestCase):
    def slots(self,busy=None,**kw):
        args=dict(first_day=date(2027,1,4),days=2,work_start=time(9),work_end=time(18),
                  timezone_name='Asia/Kolkata',weekdays=[0,1,2,3,4],duration=45,busy=busy or [],now=NOW)
        args.update(kw)
        return suggest_slots(**args)
    def test_timezone_duration_notice_and_buffer(self):
        slots=self.slots()
        self.assertEqual(slots[0]['start'],'2027-01-04T03:30:00+00:00')
        self.assertEqual(slots[0]['end'],'2027-01-04T04:15:00+00:00')
        busy=[{'start':'2027-01-04T03:30:00Z','end':'2027-01-04T04:30:00Z'}]
        self.assertEqual(self.slots(busy)[0]['start'],'2027-01-04T04:45:00+00:00')
        self.assertTrue(all(datetime.fromisoformat(s['start'])>=NOW+timedelta(hours=2) for s in slots))
    def test_weekends_no_slots_and_invalid_window(self):
        self.assertEqual(self.slots(first_day=date(2027,1,9),days=1),[])
        for kw in [dict(days=15),dict(timezone_name='invalid'),dict(weekdays=[]),dict(work_end=time(8))]:
            with self.subTest(kw=kw),self.assertRaises(WorkflowError):self.slots(**kw)
    def test_dst_gap_and_ambiguous_time_rejected(self):
        tz=zone('America/New_York')
        for day,clock in [(date(2027,3,14),time(2,30)),(date(2027,11,7),time(1,30))]:
            with self.assertRaisesRegex(WorkflowError,'daylight saving'):local_instant(day,clock,tz)
        self.assertEqual(local_instant(date(2027,3,14),time(3,30),tz).hour,7)
    def test_email_and_incomplete_freebusy_fail_closed(self):
        with self.assertRaises(WorkflowError):email('victim@example.com\nother@example.com')
        client=object.__new__(GoogleCalendar);client.account='recruiter@example.com'
        for response in [{}, {'calendars':{client.account:{'errors':[{'reason':'forbidden'}]}}},
                         {'calendars':{client.account:{'busy':[{'start':'no'}]}}}]:
            with patch.object(client,'request',return_value=response),self.assertRaises(WorkflowError):
                client.busy(NOW,NOW+timedelta(days=1))


class SchedulingTests(unittest.TestCase):
    setUp=interview_tests.InterviewTests.setUp
    upload=interview_tests.InterviewTests.upload
    fake_results=interview_tests.InterviewTests.fake_results
    seed=interview_tests.InterviewTests.seed
    def prepare(self):
        app,evaluation,job,_=self.seed()
        scheduling.init_scheduling()
        with patch('hireflow.agents.interview_agent.structured_call',return_value=(sample_plan(),{})):
            plan=create_interview(app,45,'Earlier manually proposed time','Office 2')
        interviews.approve_plan(plan)
        return app,evaluation,job,plan
    def discover(self,plan,client):
        return find_slots(plan,'candidate@example.com',date(2027,1,4),2,time(9),time(18),
                          'Asia/Kolkata',[0,1,2,3,4],calendar=client,now=NOW)
    def test_discovery_is_read_only_and_booking_requires_approval(self):
        app,_,_,plan=self.prepare();client=FakeCalendar()
        ids=self.discover(plan,client)
        self.assertEqual(len(ids),5);self.assertEqual(client.inserts,0)
        with self.assertRaises(WorkflowError):book_slot(ids[0],calendar=client,now=NOW)
        self.assertEqual(client.inserts,0)
        event=book_slot(ids[0],True,client,NOW)
        self.assertEqual(event['attendees'],[{'email':'candidate@example.com'}])
        self.assertEqual(scheduling.get_proposal(ids[0])['status'],'Booked')
        book_slot(ids[0],True,client,NOW)
        self.assertEqual(client.inserts,1)
        with self.assertRaises(WorkflowError):book_slot(ids[1],True,client,NOW)
        self.assertEqual(client.inserts,1)
    def test_lost_response_reconciles_without_resending(self):
        _,_,_,plan=self.prepare();client=FakeCalendar();key=self.discover(plan,client)[0]
        client.lose_response=True
        with self.assertRaises(WorkflowError):book_slot(key,True,client,NOW)
        self.assertEqual(scheduling.get_proposal(key)['status'],'Uncertain')
        with self.assertRaises(WorkflowError):book_slot(key,True,client,NOW)
        reconcile_booking(key,client)
        self.assertEqual(scheduling.get_proposal(key)['status'],'Booked')
        self.assertEqual(client.inserts,1)
    def test_definite_write_rejection_allows_new_explicit_approval(self):
        from hireflow.services.google_calendar import CalendarWriteRejected
        _,_,_,plan=self.prepare();client=FakeCalendar();key=self.discover(plan,client)[0]
        with patch.object(client,'insert_event',side_effect=CalendarWriteRejected('Rejected')):
            with self.assertRaises(CalendarWriteRejected):book_slot(key,True,client,NOW)
        self.assertEqual(scheduling.get_proposal(key)['status'],'Draft')
        self.assertIsNone(scheduling.get_proposal(key)['approved_at'])
        book_slot(key,True,client,NOW)
        self.assertEqual(client.inserts,1)
    def test_stale_review_and_new_conflicts_block_writes(self):
        _,evaluation,job,plan=self.prepare();client=FakeCalendar();keys=self.discover(plan,client)
        row=scheduling.get_proposal(keys[0]);client.intervals=[{'start':row['start_utc'],'end':row['end_utc']}]
        with self.assertRaisesRegex(WorkflowError,'no longer free'):book_slot(keys[0],True,client,NOW)
        applications.add_review(evaluation['id'],'Not proceeding','changed',job['revision'])
        with self.assertRaises(WorkflowError):book_slot(keys[1],True,client,NOW)
        self.assertEqual(client.inserts,0)
    def test_changed_review_during_calendar_read_blocks_save(self):
        _,evaluation,job,plan=self.prepare();client=FakeCalendar()
        def change(*args):
            applications.add_review(evaluation['id'],'Needs clarification','changed',job['revision'])
            return []
        client.busy=change
        with self.assertRaises(WorkflowError):self.discover(plan,client)
    def test_mismatched_account_and_missing_recovery_never_send(self):
        _,_,_,plan=self.prepare();client=FakeCalendar();key=self.discover(plan,client)[0]
        client.account='someoneelse@example.com'
        with self.assertRaises(WorkflowError):book_slot(key,True,client,NOW)
        client.account='recruiter@example.com'
        scheduling.reserve(key,client.account,NOW);scheduling.mark_uncertain(key)
        with self.assertRaises(WorkflowError):reconcile_booking(key,client)
        self.assertEqual(client.inserts,0)
    def test_local_reservations_prevent_overlaps_across_applications(self):
        _,_,_,plan=self.prepare();client=FakeCalendar();first=self.discover(plan,client)[0]
        # Same source on another role creates a genuinely different application.
        from hireflow.repositories import jobs
        from test_workflow import job_values
        self.job_id=jobs.save_job(job_values())
        _,_,_,second_plan=self.prepare();second=self.discover(second_plan,client)[0]
        scheduling.reserve(first,client.account,NOW)
        with self.assertRaisesRegex(WorkflowError,'holds this slot'):scheduling.reserve(second,client.account,NOW)
    def test_expired_slot_and_foreign_event_are_rejected(self):
        _,_,_,plan=self.prepare();client=FakeCalendar();key=self.discover(plan,client)[0]
        with self.assertRaisesRegex(WorkflowError,'passed'):book_slot(key,True,client,NOW+timedelta(days=20))
        scheduling.reserve(key,client.account,NOW);scheduling.mark_uncertain(key)
        client.events[key]={'id':key,'status':'cancelled'}
        with self.assertRaises(WorkflowError):reconcile_booking(key,client)
        self.assertEqual(scheduling.get_proposal(key)['status'],'Uncertain')


class SchedulingUITests(unittest.TestCase):
    setUp=SchedulingTests.setUp
    upload=SchedulingTests.upload
    fake_results=SchedulingTests.fake_results
    seed=SchedulingTests.seed
    prepare=SchedulingTests.prepare
    discover=SchedulingTests.discover

    def test_approved_interview_handoff_opens_same_candidate_and_plan(self):
        from streamlit.testing.v1 import AppTest
        app_id, evaluation, _, first_plan = self.prepare()
        with patch('hireflow.agents.interview_agent.structured_call', return_value=(sample_plan(), {})):
            second_plan = create_interview(app_id, 60, 'Another proposed time', 'Office')
        interviews.approve_plan(second_plan)

        def page():
            import streamlit as st
            from hireflow.ui.interviews import interviews_page
            from hireflow.ui.scheduling import scheduling_page
            if st.session_state.get('next_page') == 'Scheduling':
                scheduling_page()
            else:
                interviews_page()

        with patch('hireflow.ui.scheduling.account_status', return_value=None), \
             patch('hireflow.workflows.scheduling.book_slot') as book:
            app = AppTest.from_function(page, default_timeout=20).run()
            app.button(key=f'schedule_plan_{first_plan}').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox[0].value, app_id)
            self.assertEqual(app.selectbox[1].value, first_plan)
            self.assertNotEqual(first_plan, second_plan)
            book.assert_not_called()

    def test_invalid_handoff_plan_is_not_selected(self):
        from streamlit.testing.v1 import AppTest
        app_id, _, _, plan = self.prepare()
        def page():
            from hireflow.ui.scheduling import scheduling_page
            scheduling_page()
        with patch('hireflow.ui.scheduling.account_status', return_value=None):
            app = AppTest.from_function(page, default_timeout=20)
            app.session_state['handoff_application_id'] = app_id
            app.session_state['handoff_plan_id'] = 999999
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox[1].value, plan)
            self.assertTrue(any('unavailable' in warning.value for warning in app.warning))

    def test_ui_dashboard_and_models_render_without_dataframe_dependency(self):
        from streamlit.testing.v1 import AppTest
        def page():
            from hireflow.ui.overview import overview, architecture_page
            overview([])
            architecture_page()
        data=[dict(id=1,title='Test role',filename='synthetic.docx',processing_status='Ready for review')]
        settings={key:'synthetic-deployment' for key in ['JD','PARSER','MATCHER','INTERVIEW','EMBEDDING']}
        with patch('hireflow.ui.overview.list_applications_for_jobs',return_value=data), \
             patch('hireflow.core.azure.read_settings',return_value=settings):
            app=AppTest.from_function(page,default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.code),6)

    def test_ui_preview_approval_and_rerun_do_not_duplicate_booking(self):
        from streamlit.testing.v1 import AppTest
        _,_,_,plan=self.prepare();client=FakeCalendar();key=self.discover(plan,client)[0]
        def page():
            from hireflow.ui.scheduling import scheduling_page
            scheduling_page()
        with patch('hireflow.ui.scheduling.account_status',return_value=client.account), \
             patch('hireflow.workflows.scheduling.GoogleCalendar',return_value=client):
            app=AppTest.from_function(page,default_timeout=20).run()
            self.assertFalse(app.exception)
            button=next(b for b in app.button if b.key==f'book_{key}')
            self.assertTrue(button.disabled)
            next(c for c in app.checkbox if c.key==f'approve_slot_{key}').check().run()
            next(b for b in app.button if b.key==f'book_{key}').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(scheduling.get_proposal(key)['status'],'Booked')
            app.run()
            self.assertEqual(client.inserts,1)

    def test_empty_state_has_no_automatic_calendar_calls(self):
        from streamlit.testing.v1 import AppTest
        def page():
            from hireflow.ui.scheduling import scheduling_page
            scheduling_page()
        with patch('hireflow.ui.scheduling.applications.list_applications',return_value=[]), \
             patch('hireflow.ui.scheduling.account_status',return_value=None), \
             patch('hireflow.workflows.scheduling.GoogleCalendar') as client:
            app=AppTest.from_function(page,default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertTrue(any('Connect' in message.value for message in app.info))
            client.assert_not_called()


if __name__=='__main__':unittest.main()

