"""Editable offer and onboarding templates. No email or purchase actions."""


def offer_letter_draft() -> str:
    return '''OFFER LETTER — DRAFT FOR REVIEW

Date: [Date]
Candidate: [Candidate name]

Dear [Candidate name],

Following the completed hiring review, [Company name] proposes to offer you the position of [Job title], reporting to [Manager / department].

Proposed start date: [Start date]
Work location and arrangement: [Location / work arrangement]
Compensation and benefits: [Approved compensation and benefits]
Employment terms and applicable conditions: [Approved terms and conditions]
Response deadline and contact: [Deadline and contact details]

Please review the complete terms and contact [Recruiter contact] with any questions.

Sincerely,
[Authorized signatory]
[Company name]

Draft only. A recruiter and the appropriate company reviewer must verify all terms before an offer is issued. No email was sent and no employment decision was made.'''


def onboarding_checklist() -> str:
    return '''ONBOARDING CHECKLIST — DRAFT

- Confirm that the offer and start date have been approved and accepted.
- Confirm the employee's work location, manager and first-day contact.
- Arrange approved identity and employment documentation through the company's secure process.
- Request approved system access and equipment through the designated internal teams.
- Arrange orientation, initial meetings and role-specific training.
- Confirm that the employee knows how to reach their manager and support teams.

Review this checklist against company policy. No account, email, purchase or delivery has been created.'''


def prepare_offer_email(values: dict) -> dict[str, str]:
    """Build an editable draft from recruiter-entered terms; never send it."""
    if not isinstance(values, dict):
        raise ValueError('Enter the offer details before preparing a draft.')
    limits = {'candidate': 100, 'role': 100, 'company': 100, 'start_date': 100,
              'compensation': 1200, 'terms': 2000, 'contact': 200}
    fields = {}
    for name, limit in limits.items():
        value = values.get(name)
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
            raise ValueError(f"Enter {name.replace('_', ' ')} (up to {limit} characters).")
        value = value.strip()
        if '[' in value or ']' in value:
            raise ValueError('Replace all placeholders with the reviewed offer details.')
        if name in {'candidate', 'role', 'company', 'start_date', 'contact'} and ('\n' in value or '\r' in value):
            raise ValueError(f"Use one line for {name.replace('_', ' ')}.")
        fields[name] = value
    subject = f"Offer for {fields['role']}"
    body = (f"Dear {fields['candidate']},\n\n"
            f"{fields['company']} proposes to offer you the role of {fields['role']}.\n\n"
            f"Proposed start date: {fields['start_date']}\n\n"
            f"Compensation and benefits:\n{fields['compensation']}\n\n"
            f"Employment terms and conditions:\n{fields['terms']}\n\n"
            f"Please contact {fields['contact']} with any questions.\n\n"
            f"Sincerely,\n{fields['company']}")
    return {'subject': subject, 'body': body}
