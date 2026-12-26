import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from hireflow.repositories import jobs
from hireflow.services.onboarding_drafts import prepare_offer_email


def sample():
    return dict(candidate='Demo Candidate', role='Python Developer', company='Example Ltd',
                start_date='1 September 2027', compensation='INR 5 lakh per year',
                terms='Full-time; other terms to be agreed in writing.', contact='recruiter@example.com')


class OfferReviewTests(unittest.TestCase):
    def test_only_explicit_user_details_used(self):
        preview = prepare_offer_email(sample())
        self.assertEqual(preview['subject'], 'Offer for Python Developer')
        self.assertIn('Demo Candidate', preview['body'])
        self.assertIn('INR 5 lakh per year', preview['body'])
        self.assertNotIn('[', preview['body'])

    def test_empty_placeholders_and_header_injection_are_rejected(self):
        for field, value in [('terms', ''), ('compensation', '[salary]'), ('role', 'Developer\nBcc: a@example.com')]:
            values = sample()
            values[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                prepare_offer_email(values)

    def test_review_then_handoff_never_sends_or_guesses_recipient(self):
        def page():
            import streamlit as st
            from hireflow.ui.offers import offers_page
            from hireflow.ui.gmail import gmail_page
            if st.session_state.get('next_page') == 'Recruiter email':
                gmail_page('owner@example.com')
            else:
                offers_page('owner@example.com')

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(jobs, 'DATA_DIR', root), patch.object(jobs, 'DATABASE_PATH', root / 'test.db'), \
                 patch('hireflow.ui.gmail.gmail_account', return_value=None), \
                 patch('hireflow.ui.gmail.send_draft') as send:
                app = AppTest.from_function(page, default_timeout=20).run()
                data = sample()
                for label, field in [('Candidate name', 'candidate'), ('Job title', 'role'),
                                     ('Company name', 'company'), ('Proposed start date', 'start_date'),
                                     ('Recruiter contact', 'contact')]:
                    next(x for x in app.text_input if x.label == label).set_value(data[field])
                for label, field in [('Approved compensation and benefits', 'compensation'),
                                     ('Approved employment terms and conditions', 'terms')]:
                    next(x for x in app.text_area if x.label == label).set_value(data[field])
                next(x for x in app.button if x.label == 'Prepare offer preview').click().run()
                self.assertFalse(app.exception)
                self.assertTrue(app.button(key='offer_email_handoff').disabled)
                app.checkbox(key='offer_reviewed').check().run()
                app.button(key='offer_email_handoff').click().run()
                self.assertFalse(app.exception)
                self.assertEqual(next(x for x in app.text_input if x.label == 'Recipient email').value, '')
                self.assertIn('INR 5 lakh', next(x for x in app.text_area if x.label == 'Message').value)
                send.assert_not_called()
