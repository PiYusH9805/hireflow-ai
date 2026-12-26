import unittest
from hireflow.services.communication_drafts import draft_recruiter_email


class DraftTests(unittest.TestCase):
    def test_rejection_is_not_misidentified_as_selection(self):
        text = draft_recruiter_email('Draft an email for a candidate not selected')
        self.assertIn('will not be moving forward', text)
        self.assertIn('No email was sent', text)

    def test_ambiguous_purpose_requests_clarification(self):
        self.assertIn('Which email', draft_recruiter_email('Draft an email'))

    def test_invitation_contains_editable_details(self):
        text = draft_recruiter_email('Draft an interview invitation')
        self.assertIn('[Date, time and timezone]', text)
        self.assertIn('[Candidate name]', text)

    def test_negated_or_ambiguous_outcomes_ask_for_clarification(self):
        for request in [
            'Draft email for candidate not shortlisted',
            'Draft an email for candidate not rejected',
            'Do not draft a rejection email',
            "Don't draft a selection email",
            'Candidate select nahi hua email banao',
            'Draft email for unselected candidate',
            'Draft selection and rejection email',
        ]:
            with self.subTest(request=request):
                draft = draft_recruiter_email(request)
                self.assertIn('Which email', draft)
                self.assertNotIn('We would like to move forward', draft)
                self.assertNotIn('we will not be moving forward', draft)

    def test_plain_selection_still_produces_selection_draft(self):
        self.assertIn('We would like to move forward', draft_recruiter_email('Draft email for shortlisted candidate'))
