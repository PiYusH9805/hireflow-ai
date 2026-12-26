"""Generate and explicitly save an owner-scoped job description revision."""
import json

from hireflow.agents.jd_agent import ask_agent
from hireflow.repositories.jobs import JOB_FIELDS, get_job_for_owner, normalize_owner_email, save_job_for_owner


def _current_draft(job_id, owner):
    job = get_job_for_owner(job_id, owner)
    if not job or job['status'] != 'Draft':
        raise ValueError('The job is unavailable or is not an editable draft.')
    return job


def generate_revision(job_id, owner_email, instructions):
    """Ask the existing JD agent for a suggestion without changing the job."""
    owner = normalize_owner_email(owner_email)
    if not isinstance(instructions, str) or not 1 <= len(instructions.strip()) <= 1200:
        raise ValueError('Enter revision instructions of up to 1200 characters.')
    job = _current_draft(job_id, owner)
    base = {field: job[field] for field in JOB_FIELDS}
    history = [{'role': 'user', 'content': 'Existing job data to review: ' + json.dumps(base, ensure_ascii=False)}]
    request = ('Suggest a revised description for the existing job. Preserve all other fields exactly. '
               'Do not invent company details, benefits, mandatory qualifications or hiring terms. '
               'The recruiter will review and approve the suggestion. Revision request: ' + instructions.strip())
    reply = ask_agent(history, request)
    if reply.draft is None:
        return None, reply.message
    proposed = reply.draft.model_dump()
    if any(proposed[field] != base[field] for field in JOB_FIELDS if field != 'description'):
        raise ValueError('The suggestion changed other job fields. Rephrase the request and try again.')
    latest = _current_draft(job_id, owner)
    if latest['revision'] != job['revision']:
        raise ValueError('The job changed during generation. Generate a fresh suggestion.')
    return {'owner': owner, 'job_id': job_id, 'revision': job['revision'],
            'original': job['description'], 'description': proposed['description']}, reply.message


def save_revision(preview, owner_email, *, approved=False):
    """Save only the reviewed description, protected by owner and revision checks."""
    if approved is not True:
        raise ValueError('Review and explicitly approve the suggested description first.')
    owner = normalize_owner_email(owner_email)
    if not isinstance(preview, dict) or preview.get('owner') != owner:
        raise ValueError('The suggestion is unavailable for this recruiter.')
    job = _current_draft(preview.get('job_id'), owner)
    if job['revision'] != preview.get('revision') or job['description'] != preview.get('original'):
        raise ValueError('This suggestion is outdated. Generate a new one.')
    description = preview.get('description')
    if not isinstance(description, str) or not 20 <= len(description.strip()) <= 15000:
        raise ValueError('The suggested description is invalid.')
    values = {field: job[field] for field in JOB_FIELDS}
    for field in ('required_skills', 'preferred_skills'):
        values[field] = ', '.join(values[field])
    values['description'] = description.strip()
    return save_job_for_owner(values, owner, job_id=job['id'], revision=job['revision'])
