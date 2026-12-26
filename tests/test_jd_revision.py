import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hireflow.repositories import jobs
from hireflow.schemas.jd import AgentReply, JobDraft
from hireflow.services.jd_revision import generate_revision, save_revision


class JDRevisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        for name, value in [('DATA_DIR', directory), ('DATABASE_PATH', directory / 'test.db')]:
            patcher = patch.object(jobs, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        jobs.init_database()
        self.values = dict(title='Python Developer', department='Engineering', location='India',
                           work_mode='Remote', employment_type='Full-time', openings=1,
                           experience=1, required_skills='Python, SQL', preferred_skills='Azure',
                           description='Build and maintain Python applications.')
        self.job_id = jobs.save_job_for_owner(self.values, 'owner@example.com')

    def reply(self, **changes):
        value = dict(self.values)
        value.update(required_skills=['Python', 'SQL'], preferred_skills=['Azure'],
                     description='Build, test and maintain Python applications for the team.')
        value.update(changes)
        return AgentReply(message='Review the suggestion.', draft=JobDraft(**value))

    def test_generation_is_read_only_and_save_requires_approval(self):
        with patch('hireflow.services.jd_revision.ask_agent', return_value=self.reply()) as agent:
            preview, _ = generate_revision(self.job_id, 'owner@example.com', 'Make responsibilities clearer')
        agent.assert_called_once()
        self.assertEqual(jobs.get_job_for_owner(self.job_id, 'owner@example.com')['revision'], 1)
        with self.assertRaises(ValueError): save_revision(preview, 'owner@example.com')
        save_revision(preview, 'owner@example.com', approved=True)
        updated = jobs.get_job_for_owner(self.job_id, 'owner@example.com')
        self.assertEqual(updated['revision'], 2)
        self.assertEqual(updated['description'], preview['description'])
        self.assertEqual(updated['required_skills'], ['Python', 'SQL'])
        self.assertEqual(updated['experience'], 1)
        with self.assertRaises(ValueError): save_revision(preview, 'owner@example.com', approved=True)

    def test_other_owner_or_archived_draft_never_reaches_model(self):
        with patch('hireflow.services.jd_revision.ask_agent') as agent:
            with self.assertRaises(ValueError): generate_revision(self.job_id, 'other@example.com', 'Improve clarity')
            jobs.change_status_for_owner(self.job_id, 1, 'Archived', 'owner@example.com')
            with self.assertRaises(ValueError): generate_revision(self.job_id, 'owner@example.com', 'Improve clarity')
            agent.assert_not_called()

    def test_model_changes_to_structured_fields_are_rejected(self):
        with patch('hireflow.services.jd_revision.ask_agent', return_value=self.reply(experience=4)):
            with self.assertRaisesRegex(ValueError, 'other job fields'):
                generate_revision(self.job_id, 'owner@example.com', 'Improve clarity')
        self.assertEqual(jobs.get_job_for_owner(self.job_id, 'owner@example.com')['revision'], 1)

    def test_job_changed_during_generation_or_after_preview_is_rejected(self):
        def change(*args):
            jobs.save_job_for_owner(self.values, 'owner@example.com', job_id=self.job_id, revision=1)
            return self.reply()
        with patch('hireflow.services.jd_revision.ask_agent', side_effect=change):
            with self.assertRaisesRegex(ValueError, 'changed during'):
                generate_revision(self.job_id, 'owner@example.com', 'Improve clarity')
        with patch('hireflow.services.jd_revision.ask_agent', return_value=self.reply()):
            preview, _ = generate_revision(self.job_id, 'owner@example.com', 'Improve clarity')
        jobs.save_job_for_owner(self.values, 'owner@example.com', job_id=self.job_id, revision=2)
        with self.assertRaisesRegex(ValueError, 'outdated'):
            save_revision(preview, 'owner@example.com', approved=True)

    def test_preview_cannot_be_saved_by_another_recruiter(self):
        with patch('hireflow.services.jd_revision.ask_agent', return_value=self.reply()):
            preview, _ = generate_revision(self.job_id, 'owner@example.com', 'Improve clarity')
        with self.assertRaises(ValueError): save_revision(preview, 'other@example.com', approved=True)
        self.assertEqual(jobs.get_job_for_owner(self.job_id, 'owner@example.com')['revision'], 1)

    def test_ui_requires_review_before_save(self):
        from streamlit.testing.v1 import AppTest
        def page():
            from hireflow.ui.jobs import manage_jobs
            from hireflow.repositories.jobs import list_jobs_for_owner
            manage_jobs(list_jobs_for_owner('owner@example.com'), 'owner@example.com')
        with patch('hireflow.services.jd_revision.ask_agent', return_value=self.reply()) as agent:
            app = AppTest.from_function(page, default_timeout=20).run()
            next(x for x in app.text_area if x.label == 'What should improve?').set_value('Improve clarity')
            next(x for x in app.checkbox if 'sending this job' in x.label).check()
            next(x for x in app.button if x.label == 'Generate revision suggestion').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(jobs.get_job_for_owner(self.job_id, 'owner@example.com')['revision'], 1)
            self.assertTrue(next(x for x in app.button if x.label == 'Save approved revision').disabled)
            next(x for x in app.checkbox if 'reviewed the suggestion' in x.label).check().run()
            next(x for x in app.button if x.label == 'Save approved revision').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(jobs.get_job_for_owner(self.job_id, 'owner@example.com')['revision'], 2)
            agent.assert_called_once()
