import unittest
from hireflow.services.source_references import source_catalog, ReferencedProfile, resolve_references, reference_call
from pydantic import ValidationError
from hireflow.schemas.resumes import ResumeProfile, validate_profile, WorkflowError


class SourceReferenceTests(unittest.TestCase):
    def test_provider_schema_restricts_ids_to_current_resume(self):
        catalog = source_catalog([{'id':'p1', 'text':'Python'}])
        def provider(role, prompt, payload, schema):
            data = dict(facts=[dict(category='skill', statement='Python', evidence=[dict(evidence_id='p9:L1')])], uncertainties=[])
            with self.assertRaises(ValidationError):
                schema.model_validate(data)
            data['facts'][0]['evidence'][0]['evidence_id'] = 'p1:L1'
            return schema.model_validate(data), {}
        output, _ = reference_call(provider, ResumeProfile, catalog)('PARSER', '', '', ResumeProfile)
        self.assertEqual(output.facts[0].evidence[0].quote, 'Python')

    def test_resolves_exact_original_unicode_and_multiple_lines(self):
        blocks = [{'id': 'p1', 'text': '2023\u00a0-\u00a02027\nPython developer'}]
        output = ReferencedProfile(facts=[dict(category='experience', statement='Developer',
            evidence=[dict(evidence_id='p1:L1'), dict(evidence_id='p1:L2')])], uncertainties=[])
        profile = resolve_references(output, ResumeProfile, source_catalog(blocks))
        validate_profile(profile, blocks)
        self.assertEqual(profile.facts[0].evidence[0].quote, '2023\u00a0-\u00a02027')
        self.assertEqual(profile.facts[0].evidence[1].quote, 'Python developer')

    def test_unknown_reference_is_rejected(self):
        output = ReferencedProfile(facts=[dict(category='skill', statement='Python',
            evidence=[dict(evidence_id='p2:L1')])], uncertainties=[])
        with self.assertRaises(WorkflowError):
            resolve_references(output, ResumeProfile, source_catalog([{'id':'p1','text':'Python'}]))
