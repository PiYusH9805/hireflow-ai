"""Owner-scoped operational summary from actual local records."""
from collections import Counter

from hireflow.repositories.jobs import list_jobs_for_owner, normalize_owner_email
from hireflow.repositories.applications import list_applications_for_jobs


def generate_hiring_report(owner_email: str) -> str:
    owner = normalize_owner_email(owner_email)
    jobs = list_jobs_for_owner(owner)
    applications = list_applications_for_jobs([job['id'] for job in jobs])
    counts = Counter(item['processing_status'] for item in applications)
    lines = [
        'Hiring workspace summary',
        f"Total jobs: {len(jobs)}",
        f"Draft jobs: {sum(job['status'] == 'Draft' for job in jobs)}",
        f"Archived jobs: {sum(job['status'] == 'Archived' for job in jobs)}",
        f'Total applications: {len(applications)}',
        '', 'Application processing status:',
    ]
    lines.extend(f'- {status}: {count}' for status, count in sorted(counts.items()))
    if not counts:
        lines.append('- No applications yet.')
    lines.extend(['', 'Jobs and application processing:'])
    if not jobs:
        lines.append('- No jobs in this workspace yet.')
    by_job = {}
    for application in applications:
        by_job.setdefault(application['job_id'], Counter())[application['processing_status']] += 1
    for job in jobs:
        statuses = by_job.get(job['id'], Counter())
        total = sum(statuses.values())
        lines.append(f"- Job #{job['id']} · {job['title']} [{job['status']}]: {total} local application(s).")
        if statuses:
            detail = ', '.join(f'{status}: {count}' for status, count in sorted(statuses.items()))
            lines.append(f'  Processing: {detail}.')
    lines.extend(['', 'Counts reflect applications stored in HireFlow, including archived jobs.',
                  'Processing status is not a hiring decision or a publication status.'])
    return '\n'.join(lines)
