import unittest
from unittest.mock import patch
from hireflow.repositories import applications, interviews, jobs
from hireflow.schemas.interviews import InterviewPlan
from hireflow.schemas.resumes import WorkflowError
from hireflow.workflows.interview import create_interview
from hireflow.agents.interview_agent import prepare_interview
import test_workflow


def sample_plan():
    return InterviewPlan(questions=[dict(criterion_id='required-1',question=f'Explain Python concept {n}.',
        evidence_ids=[],listen_for=['Concrete example and tradeoffs'],minutes=5) for n in range(3)],
        interviewer_notes=['Ask the same core questions across candidates.'])


class InterviewTests(unittest.TestCase):
    setUp=test_workflow.WorkflowTests.setUp
    upload=test_workflow.WorkflowTests.upload
    fake_results=test_workflow.WorkflowTests.fake_results

    def seed(self,shortlist=True):
        interviews.init_interviews()
        app_id,_,extraction=self.upload()
        profile,result=self.fake_results(extraction)
        job=jobs.list_jobs()[0]
        criteria=[dict(id='required-1',label='Python',kind='required'),dict(id='required-2',label='SQL',kind='required')]
        run=applications.begin_run(app_id)
        applications.finish_run(app_id,run,job,profile.model_dump(),{**result.model_dump(),'criteria':criteria},{})
        evaluation=applications.list_evaluations(app_id)[0]
        if shortlist:
            applications.add_review(evaluation['id'],'Shortlist for interview','Synthetic test',job['revision'])
        return app_id,evaluation,job,extraction

    def test_generation_requires_human_shortlist_before_model_call(self):
        app_id,_,_,_=self.seed(False)
        with patch('hireflow.agents.interview_agent.structured_call') as model:
            with self.assertRaises(WorkflowError):
                create_interview(app_id,45,'20 Oct 2026 15:00 IST','Office')
            model.assert_not_called()

    def test_interview_ui_generation_and_approval(self):
        from streamlit.testing.v1 import AppTest
        self.seed()
        def page():
            from hireflow.ui.interviews import interviews_page
            interviews_page()
        def button(app,label):return next(b for b in app.button if b.label==label)
        with patch('hireflow.agents.interview_agent.structured_call',return_value=(sample_plan(),{})) as model:
            app=AppTest.from_function(page,default_timeout=15).run()
            app.text_input[0].set_value('20 Oct 2026 15:00 IST')
            app.text_area[0].set_value('Office')
            app.checkbox[0].check()
            button(app,'Generate interview draft').click().run()
            self.assertFalse(app.exception)
            app.checkbox[-1].check().run()
            button(app,'Approve preparation draft').click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any('Preparation approved' in s.value for s in app.success))
            app.run()
            self.assertEqual(model.call_count,1)

    def test_draft_persists_and_approval_is_separate_and_idempotent(self):
        app_id,evaluation,_,_=self.seed()
        with patch('hireflow.agents.interview_agent.structured_call',return_value=(sample_plan(),{})):
            plan_id=create_interview(app_id,45,'20 Oct 2026 15:00 IST','Office')
        draft=interviews.list_plans(evaluation['id'])[0]
        self.assertIsNone(draft['approved_at'])
        self.assertIn('20 Oct 2026 15:00 IST',draft['invitation'])
        interviews.approve_plan(plan_id)
        stamp=interviews.list_plans(evaluation['id'])[0]['approved_at']
        interviews.approve_plan(plan_id)
        self.assertEqual(stamp,interviews.list_plans(evaluation['id'])[0]['approved_at'])

    def test_changed_review_blocks_approval(self):
        app_id,evaluation,job,_=self.seed()
        with patch('hireflow.agents.interview_agent.structured_call',return_value=(sample_plan(),{})):
            plan_id=create_interview(app_id,45,'Tomorrow 15:00 IST','Office')
        applications.add_review(evaluation['id'],'Not proceeding','Changed decision',job['revision'])
        with self.assertRaises(WorkflowError): interviews.approve_plan(plan_id)

    def test_changed_review_during_generation_blocks_save(self):
        app_id,evaluation,job,_=self.seed()
        def change(*args):
            applications.add_review(evaluation['id'],'Needs clarification','Recheck',job['revision'])
            return sample_plan(),{}
        with patch('hireflow.agents.interview_agent.structured_call',side_effect=change):
            with self.assertRaises(WorkflowError): create_interview(app_id,45,'Tomorrow 15:00 IST','Office')
        self.assertEqual(interviews.list_plans(evaluation['id']),[])

    def test_bad_criteria_citations_and_time_fail_closed(self):
        _,evaluation,job,extraction=self.seed()
        for kind in ('criterion','evidence','time'):
            plan=sample_plan()
            if kind=='criterion':plan.questions[0].criterion_id='invented'
            if kind=='evidence':plan.questions[0].evidence_ids=['p999:L1']
            if kind=='time':
                for q in plan.questions:q.minutes=20
            with self.subTest(kind=kind), patch('hireflow.agents.interview_agent.structured_call',return_value=(plan,{})) as model:
                with self.assertRaises(WorkflowError):prepare_interview(job,evaluation,extraction['blocks'],45)
                self.assertEqual(model.call_count,2)
