"""Owner-scoped, on-demand review of local application counts."""
from collections import Counter
from datetime import datetime, timedelta, timezone

from hireflow.repositories.jobs import list_jobs_for_owner, normalize_owner_email
from hireflow.repositories.applications import list_applications_for_jobs
from hireflow.repositories.monitoring import list_alerts


def review_application_counts(owner_email: str, *, now: datetime | None = None) -> str:
    """Show draft roles at least seven days old and their local application count.

    Job creation time is not a publication date. This function is read-only;
    it does not schedule itself, change a JD, or send any notification.
    """
    owner = normalize_owner_email(owner_email)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('Current time must include a timezone.')
    roles = [job for job in list_jobs_for_owner(owner) if job['status'] == 'Draft']
    counts = Counter(row['job_id'] for row in list_applications_for_jobs([job['id'] for job in roles]))
    due = []
    unknown = 0
    for job in roles:
        try:
            created = datetime.fromisoformat(job['created_at'].replace('Z', '+00:00'))
            if created.tzinfo is None or created.utcoffset() is None:
                raise ValueError('Missing timezone')
        except (KeyError, TypeError, ValueError, AttributeError):
            unknown += 1
            continue
        if created <= now - timedelta(days=7):
            due.append((job, counts[job['id']]))
    lines = ['Application review — local draft jobs']
    if not due:
        lines.append('No draft jobs are currently due for a seven-day review.')
    for job, count in due:
        lines.append(f"- Job #{job['id']} · {job['title']}: {count} local application(s).")
        if count < 5:
            lines.append('  Consider reviewing the role and sourcing plan; the target of 5 is a review prompt, not a hiring threshold.')
    if unknown:
        lines.append(f'{unknown} job(s) had an invalid creation time and were omitted; inspect those records manually.')
    lines.append('Age is measured from local draft creation, not from job-board publication. Counts include only applications stored in HireFlow.')
    alerts = list_alerts(owner)
    if alerts:
        lines.append('Recent saved monitoring alerts:')
        for alert in alerts:
            lines.append(f"- Job #{alert['job_id']} · {alert['title']}: {alert['application_count']} application(s) when checked on {alert['created_at']} (week {alert['cycle']}).")
    lines.append('This is an on-demand check; no notification was scheduled or sent by this request.')
    return '\n'.join(lines)
