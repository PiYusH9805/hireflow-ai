import unittest
from unittest.mock import patch
from hireflow.schemas.resumes import Evidence, check_evidence, WorkflowError, ResumeProfile
from hireflow.agents.resume_agent import parse_resume


class CitationFormattingTests(unittest.TestCase):
    def test_pdf_nonbreaking_space_mistranscribed_as_nul(self):
        blocks = [{'id': 'p1', 'text': '2025\u00a0-\u00a02026 Developer'}]
        evidence = [Evidence(source_id='p1', quote='2025 \x00-\x00 2026 Developer')]
        check_evidence(evidence, blocks)
        self.assertEqual(evidence[0].quote, blocks[0]['text'])
        with self.assertRaises(WorkflowError):
            check_evidence([Evidence(source_id='p1', quote='2025\x00Developer')], blocks)

    def test_whitespace_only_difference_restores_original_quote(self):
        blocks = [{'id': 'p1', 'text': 'Skills: Python\n  and\tSQL.'}]
        evidence = [Evidence(source_id='p1', quote='Python and SQL')]
        check_evidence(evidence, blocks)
        self.assertEqual(evidence[0].quote, 'Python\n  and\tSQL')

    def test_invention_omission_and_wrong_page_still_fail(self):
        blocks = [{'id': 'p1', 'text': 'Skills: Python\n and SQL. Experience: 2 years.'}]
        for quote, source in [('Skills: SQL', 'p1'), ('Experience: 5 years', 'p1'),
                              ('Python and SQL', 'p2'), ('python and SQL', 'p1')]:
            with self.subTest(quote=quote), self.assertRaises(WorkflowError):
                check_evidence([Evidence(source_id=source, quote=quote)], blocks)

    def test_repair_receives_failed_output_and_location(self):
        profile = ResumeProfile(facts=[dict(category='skill', statement='SQL',
            evidence=[dict(source_id='p1', quote='Invented')])], uncertainties=[])
        with patch('hireflow.agents.resume_agent.structured_call', return_value=(profile, {})) as call:
            with self.assertRaises(WorkflowError):
                parse_resume([{'id': 'p1', 'text': 'Python and SQL'}])
            payload = call.call_args_list[1].args[2]
            self.assertIn('previous_output_untrusted', payload)
            self.assertIn('Resume parser fact 1', payload)
            self.assertEqual(call.call_count, 2)
