import json
import os
from io import BytesIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docx import Document
from pypdf import PdfWriter
from streamlit.testing.v1 import AppTest
from hireflow.repositories import jobs, applications
from hireflow.services.documents import extract_resume
from hireflow.services.retrieval import chunks_from_blocks, retrieve_evidence
from hireflow.schemas.resumes import ResumeProfile, MatchResult, WorkflowError, validate_profile
from hireflow.workflows.screening import run_screening

ROOT = Path(__file__).resolve().parents[1]


def job_values():
    return dict(title='Python Developer', department='Engineering', location='India',
                work_mode='Remote', employment_type='Full-time', openings=1, experience=0,
                required_skills='Python, SQL', preferred_skills='',
                description='Develop backend APIs and maintain tested Python services.')


def resume_bytes():
    doc = Document()
    doc.add_paragraph('SYNTHETIC TEST RESUME')
    doc.add_paragraph('Skills: Python and SQL. Built a Python API with SQL queries.')
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = 'Project'
    table.cell(0, 1).text = 'Backend API'
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()


def field(elements, label):
    return next(item for item in elements if item.label == label)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        for name, value in [('DATA_DIR', Path(self.directory.name)), ('DATABASE_PATH', Path(self.directory.name) / 'hireflow.db')]:
            patcher = patch.object(jobs, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        jobs.init_database()
        applications.init_applications()
        self.job_id = jobs.save_job(job_values())

    def upload(self):
        content = resume_bytes()
        extraction = extract_resume('../resume.docx', content)
        app_id, _ = applications.add_application(self.job_id, content, extraction)
        return app_id, content, extraction

    def fake_results(self, extraction):
        source = next(block for block in extraction['blocks'] if 'Skills:' in block['text'])
        evidence = [{'source_id': source['id'], 'quote': 'Python and SQL'}]
        profile = ResumeProfile.model_validate({'facts': [{'category': 'skill', 'statement': 'Python and SQL', 'evidence': evidence}], 'uncertainties': []})
        result = MatchResult.model_validate({'assessments': [
            {'criterion_id': key, 'status': 'supported', 'explanation': 'Explicitly listed.', 'evidence': evidence}
            for key in ('required-1', 'required-2')], 'limitations': ['Synthetic fixture only.']})
        return profile, result

    def test_upload_preserves_tables_and_deduplicates_per_job(self):
        app_id, content, extraction = self.upload()
        self.assertEqual(extraction['filename'], 'resume.docx')
        self.assertTrue(any('Backend API' in block['text'] for block in extraction['blocks']))
        self.assertEqual(applications.add_application(self.job_id, content, extraction), (app_id, False))
        second_job = jobs.save_job(job_values())
        self.assertTrue(applications.add_application(second_job, content, extraction)[1])
        self.assertEqual(bytes(applications.get_application(app_id)['original']), content)

    def test_rejects_invalid_empty_oversized_and_scanned_files(self):
        for name, data in [('bad.pdf', b'not a pdf'), ('empty.docx', b''), ('bad.exe', b'hello'),
                           ('big.docx', b'a' * (5 * 1024 * 1024 + 1))]:
            with self.subTest(name=name), self.assertRaises(WorkflowError):
                extract_resume(name, data)
        writer = PdfWriter()
        writer.add_blank_page(width=612, height=792)
        stream = BytesIO()
        writer.write(stream)
        with self.assertRaisesRegex(WorkflowError, 'OCR'):
            extract_resume('scan.pdf', stream.getvalue())

    def test_citations_must_exist_in_this_resume(self):
        _, _, extraction = self.upload()
        profile, _ = self.fake_results(extraction)
        validate_profile(profile, extraction['blocks'])
        profile.facts[0].evidence[0].quote = 'Invented skill'
        with self.assertRaises(WorkflowError):
            validate_profile(profile, extraction['blocks'])

    def test_invalid_quote_gets_one_repair_attempt_then_fails_closed(self):
        from hireflow.agents.resume_agent import parse_resume
        _, _, extraction = self.upload()
        valid, _ = self.fake_results(extraction)
        invalid = valid.model_copy(deep=True)
        invalid.facts[0].evidence[0].quote = 'Skills: SQL'
        with patch('hireflow.agents.resume_agent.structured_call', side_effect=[(invalid, {}), (valid, {})]) as call:
            _, metadata = parse_resume(extraction['blocks'])
            self.assertEqual(call.call_count, 2)
            self.assertEqual(metadata['validation_attempts'], 2)
        with patch('hireflow.agents.resume_agent.structured_call', return_value=(invalid, {})) as call:
            with self.assertRaises(WorkflowError):
                parse_resume(extraction['blocks'])
            self.assertEqual(call.call_count, 2)

    def test_chunk_bounds_and_candidate_local_hybrid_retrieval(self):
        blocks = [{'id': 'p1', 'text': 'Python API developer ' * 180}, {'id': 'p2', 'text': 'SQL queries and databases'}]
        chunks = chunks_from_blocks(blocks)
        self.assertTrue(all(len(chunk['text']) <= 1200 for chunk in chunks))
        def embed(texts):
            return [[1.0, 0.0] if 'SQL' in text else [0.0, 1.0] for text in texts], 'test-embedding'
        with patch('hireflow.services.retrieval.embed_texts', side_effect=embed):
            result, metadata = retrieve_evidence(blocks, [{'id': 'sql', 'label': 'SQL'}])
        self.assertEqual(result['sql'][0]['source_id'], 'p2')
        self.assertEqual(metadata['embedding_deployment'], 'test-embedding')

    def test_graph_persists_versions_and_requires_current_human_review(self):
        app_id, _, extraction = self.upload()
        profile, result = self.fake_results(extraction)
        with patch('hireflow.agents.resume_agent.structured_call', return_value=(profile, {'deployment': 'fake'})), \
             patch('hireflow.agents.matching_agent.structured_call', return_value=(result, {'deployment': 'fake'})), \
             patch('hireflow.services.retrieval.embed_texts', side_effect=lambda texts: ([[1.0, 0.0]] * len(texts), 'fake-embed')):
            run_screening(app_id)
            run_screening(app_id)
        evaluations = applications.list_evaluations(app_id)
        self.assertEqual(len(evaluations), 2)
        self.assertEqual(applications.get_application(app_id)['processing_status'], 'Ready for review')
        applications.add_review(evaluations[0]['id'], 'Needs clarification', 'Check source.', 1)
        self.assertEqual(len(applications.list_reviews(evaluations[0]['id'])), 1)
        jobs.save_job(job_values(), self.job_id, 1)
        with self.assertRaises(WorkflowError):
            applications.add_review(evaluations[0]['id'], 'Shortlist for interview', '', 1)

    def test_failure_is_saved_and_does_not_create_evaluation(self):
        app_id, _, _ = self.upload()
        with patch('hireflow.workflows.screening.parse_resume', side_effect=RuntimeError('private error detail')):
            with self.assertRaises(WorkflowError):
                run_screening(app_id)
        app = applications.get_application(app_id)
        self.assertEqual(app['processing_status'], 'Failed')
        self.assertNotIn('private error detail', app['error'])
        self.assertEqual(applications.list_evaluations(app_id), [])

    def test_processing_lease_prevents_duplicate_parallel_run(self):
        app_id, _, _ = self.upload()
        applications.begin_run(app_id)
        with self.assertRaisesRegex(WorkflowError, 'already processing'):
            applications.begin_run(app_id)

    def test_old_jobs_preserved_by_idempotent_schema_setup(self):
        jobs.init_database()
        applications.init_applications()
        self.assertEqual(len(jobs.list_jobs()), 1)
        self.assertEqual(jobs.list_jobs()[0]['id'], self.job_id)

    def test_ui_pages_and_evaluation_review(self):
        app_id, _, extraction = self.upload()
        profile, result = self.fake_results(extraction)
        with patch('hireflow.workflows.screening.parse_resume', return_value=(profile, {})), \
             patch('hireflow.workflows.screening.retrieve_evidence', return_value=({}, {})), \
             patch('hireflow.workflows.screening.match_candidate', return_value=(result, {}, [
                 {'id': 'required-1', 'label': 'Python'}, {'id': 'required-2', 'label': 'SQL'}])):
            run_screening(app_id)
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=30).run()
        for page in ('Create job', 'Manage jobs', 'Applications', 'System & models', 'Hiring Assistant', 'Overview'):
            app.sidebar.radio[0].set_value(page).run()
            self.assertEqual(len(app.exception), 0, page)
        app.sidebar.radio[0].set_value('Applications').run()
        field(app.checkbox, 'I reviewed the original resume and the evidence for this decision.').check()
        field(app.button, 'Save human review').click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(app.success)


if __name__ == '__main__':
    unittest.main()
