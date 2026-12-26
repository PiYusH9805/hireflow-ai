"""Durable local review alerts, scoped to a recruiter and deduplicated per week."""
from datetime import datetime, timedelta, timezone
from hireflow.repositories.jobs import connection, normalize_owner_email


def collect_due_alerts(owner_email: str, *, now: datetime | None = None) -> int:
    owner = normalize_owner_email(owner_email)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('Current time must include a timezone.')
    created_count = 0
    with connection() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS monitoring_alerts (
            job_id INTEGER NOT NULL REFERENCES jobs(id),
            owner_email TEXT NOT NULL,
            cycle INTEGER NOT NULL CHECK(cycle >= 1),
            application_count INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY(job_id, cycle)
        )''')
        rows = db.execute('''SELECT j.id, j.created_at, COUNT(a.id) AS total
            FROM jobs j LEFT JOIN applications a ON a.job_id=j.id
            WHERE j.owner_email=? AND j.status='Draft'
            GROUP BY j.id, j.created_at''', (owner,)).fetchall()
        for row in rows:
            try:
                created = datetime.fromisoformat(row['created_at'].replace('Z', '+00:00'))
                if created.tzinfo is None or created.utcoffset() is None:
                    continue
                cycle = (now - created).days // 7
            except (TypeError, ValueError, AttributeError):
                continue
            if cycle < 1:
                continue
            result = db.execute('''INSERT OR IGNORE INTO monitoring_alerts
                (job_id, owner_email, cycle, application_count, created_at)
                VALUES (?, ?, ?, ?, ?)''',
                (row['id'], owner, cycle, row['total'], now.isoformat(timespec='seconds')))
            created_count += result.rowcount
    return created_count


def list_alerts(owner_email: str, limit: int = 20) -> list[dict]:
    owner = normalize_owner_email(owner_email)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Alert limit must be between 1 and 100.')
    with connection() as db:
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitoring_alerts'").fetchone()
        if not exists:
            return []
        rows = db.execute('''SELECT m.job_id, j.title, m.cycle, m.application_count, m.created_at
            FROM monitoring_alerts m JOIN jobs j ON j.id=m.job_id
            WHERE m.owner_email=? AND j.owner_email=?
            ORDER BY m.created_at DESC, m.job_id DESC LIMIT ?''', (owner, owner, limit)).fetchall()
    return [dict(row) for row in rows]
