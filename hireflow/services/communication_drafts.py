"""Deterministic email drafts; this module never sends a message."""
import re


def draft_recruiter_email(request: str) -> str:
    """Create a draft with editable placeholders, or ask for its purpose."""
    text = re.sub(r'[^a-z0-9]+', ' ', request.casefold())
    options = {
        'interview': ('Interview invitation',
            'We would like to invite you to an interview for the [Job title] role. '
            'Proposed date and time: [Date, time and timezone]. '
            'Location or meeting link: [Meeting details]. Please let us know if this works for you.'),
        'follow_up': ('Application follow-up',
            'Thank you for your interest in the [Job title] role. '
            'We are following up regarding your application. [Add the update or question here.]'),
        'selection': ('Update on your application',
            'Thank you for applying for the [Job title] role. '
            'We would like to move forward with the next step. [Add the approved next-step details here.]'),
        'rejection': ('Update on your application',
            'Thank you for your interest in the [Job title] role and for the time you invested in the process. '
            'After review, we will not be moving forward with your application for this role. '
            'We appreciate your interest and wish you the best.'),
    }
    markers = {
        'interview': ('interview',),
        'follow_up': ('follow up', 'followup', 'reminder'),
        'selection': ('selected', 'selection', 'shortlist', 'shortlisted'),
        'rejection': ('reject', 'rejection', 'rejected', 'not selected'),
    }
    clarification = ('Which email should I draft: interview invitation, selection update, '
                     'rejection update, or follow-up? I will not send it automatically.')
    # Only "not selected" is an explicitly supported negative outcome. Any
    # other negation may change the meaning, so ask instead of guessing.
    without_supported_phrase = re.sub(r'\bnot selected\b', ' ', text)
    if re.search(r"\b(?:not|no|never|dont|don t|isn t|wasn t|cannot|can t|nahi|nahin|nhi|mat)\b", without_supported_phrase):
        return clarification
    matches = [kind for kind, words in markers.items()
               if any(re.search(r'\b' + re.escape(word) + r'\b', text) for word in words)]
    if re.search(r'\bnot selected\b', text) and 'rejection' in matches:
        matches = [kind for kind in matches if kind != 'selection']
    if len(matches) != 1:
        return clarification
    subject, body = options[matches[0]]
    return (f'Subject: {subject} — [Job title]\n\nHello [Candidate name],\n\n'
            f'{body}\n\nBest regards,\n[Recruiter name]\n\n'
            'Draft only: verify the decision, recipient and details before sending. No email was sent.')


def email_draft_fields(draft: str) -> dict[str, str] | None:
    """Extract the subject and body only from our own completed draft format."""
    marker = '\n\nDraft only: verify the decision, recipient and details before sending. No email was sent.'
    if not isinstance(draft, str) or not draft.startswith('Subject: ') or not draft.endswith(marker):
        return None
    subject, separator, body = draft[len('Subject: '):-len(marker)].partition('\n\n')
    if not separator or not subject.strip() or not body.strip():
        return None
    return {'subject': subject.strip(), 'body': body.strip()}
