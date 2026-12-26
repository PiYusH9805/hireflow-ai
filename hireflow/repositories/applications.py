"""Atomic application storage, processing leases, result versions and human reviews."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from hireflow.repositories.jobs import connection, utc_now, normalize_owner_email
from hireflow.schemas.resumes import WorkflowError


def init_applications():
    with connection() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL REFERENCES jobs(id),
            filename TEXT NOT NULL,
            file_hash TEXT NOT NULL,
            original BLOB NOT NULL,
            extraction_json TEXT NOT NULL,
            processing_status TEXT NOT NULL DEFAULT 'Uploaded',
            current_run TEXT,
            started_at TEXT,
            error TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(job_id, file_hash)
        );
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER NOT NULL REFERENCES applications(id),
            job_revision INTEGER NOT NULL,
            job_snapshot TEXT NOT NULL,
            profile_json TEXT NOT NULL,
            result_json TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evaluation_id INTEGER NOT NULL REFERENCES evaluations(id),
            decision TEXT NOT NULL,
            notes TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS workflow_runs (
            id TEXT PRIMARY KEY,
            application_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            error TEXT
        );
        ''')


def add_application(job_id: int, content: bytes, extraction: dict) -> tuple[int, bool]:
    digest = hashlib.sha256(content).hexdigest()
    with connection() as db:
        job = db.execute('SELECT status FROM jobs WHERE id=?', (job_id,)).fetchone()
        if not job or job['status'] != 'Draft':
            raise WorkflowError('Choose a non-archived job for this application.')
        existing = db.execute('SELECT id FROM applications WHERE job_id=? AND file_hash=?', (job_id, digest)).fetchone()
        if existing:
            return existing['id'], False
        cursor = db.execute('''INSERT INTO applications(job_id,filename,file_hash,original,extraction_json,created_at)
                               VALUES(?,?,?,?,?,?)''',
                            (job_id, extraction['filename'], digest, content, json.dumps(extraction), utc_now()))
        return cursor.lastrowid, True


def add_application_for_owner(
    job_id: int,
    content: bytes,
    extraction: dict,
    owner_email: str,
) -> tuple[int, bool]:
    """Add a resume only to a Draft job owned by the recruiter."""

    if type(job_id) is not int or job_id <= 0:
        raise WorkflowError("Choose a valid job for this application.")
    if not isinstance(content, (bytes, bytearray)) or not content:
        raise WorkflowError("The uploaded resume is empty or invalid.")
    if not isinstance(extraction, dict) or not extraction.get("filename"):
        raise WorkflowError("Resume extraction details are missing.")

    owner = normalize_owner_email(owner_email)
    digest = hashlib.sha256(bytes(content)).hexdigest()

    with connection() as db:
        job = db.execute(
            "SELECT status FROM jobs WHERE id = ? AND owner_email = ?",
            (job_id, owner),
        ).fetchone()

        if not job or job["status"] != "Draft":
            raise WorkflowError(
                "Choose a Draft job that belongs to your recruiter account."
            )

        existing = db.execute(
            "SELECT id FROM applications WHERE job_id = ? AND file_hash = ?",
            (job_id, digest),
        ).fetchone()
        if existing:
            return int(existing["id"]), False

        cursor = db.execute(
            """
            INSERT INTO applications (
                job_id, filename, file_hash, original, extraction_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                extraction["filename"],
                digest,
                bytes(content),
                json.dumps(extraction),
                utc_now(),
            ),
        )
        return int(cursor.lastrowid), True


def list_applications(job_id: int | None = None):
    with connection() as db:
        rows = db.execute('''SELECT a.id,a.job_id,a.filename,a.processing_status,a.created_at,j.title
            FROM applications a JOIN jobs j ON j.id=a.job_id
            WHERE (? IS NULL OR a.job_id=?) ORDER BY a.id DESC''', (job_id, job_id)).fetchall()
    return [dict(row) for row in rows]


def get_application(application_id: int):
    with connection() as db:
        row = db.execute('SELECT * FROM applications WHERE id=?', (application_id,)).fetchone()
    if not row:
        raise WorkflowError('Application not found.')
    result = dict(row)
    result['extraction'] = json.loads(result.pop('extraction_json'))
    return result


def begin_run(application_id: int) -> str:
    now = utc_now()
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat(timespec='seconds')
    run_id = uuid4().hex
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM applications WHERE id=?', (application_id,)).fetchone()
        if not row:
            raise WorkflowError('Application not found.')
        if row['processing_status'] == 'Processing' and row['started_at'] > cutoff:
            raise WorkflowError('This application is already processing. If the app crashed, retry after 15 minutes.')
        if row['current_run']:
            db.execute("UPDATE workflow_runs SET status='Interrupted',finished_at=? WHERE id=? AND status='Processing'",
                       (now, row['current_run']))
        db.execute("UPDATE applications SET processing_status='Processing',current_run=?,started_at=?,error=NULL WHERE id=?",
                   (run_id, now, application_id))
        db.execute('INSERT INTO workflow_runs(id,application_id,status,started_at) VALUES(?,?,?,?)',
                   (run_id, application_id, 'Processing', now))
    return run_id


def finish_run(application_id: int, run_id: str, job: dict, profile: dict, result: dict, metadata: dict):
    with connection() as db:
        cursor = db.execute("UPDATE applications SET processing_status='Ready for review',error=NULL WHERE id=? AND current_run=?",
                            (application_id, run_id))
        if cursor.rowcount != 1:
            raise WorkflowError('This processing attempt was superseded. Refresh the application.')
        db.execute('''INSERT INTO evaluations(application_id,job_revision,job_snapshot,profile_json,result_json,metadata_json,created_at)
                      VALUES(?,?,?,?,?,?,?)''', (application_id, job['revision'], json.dumps(job), json.dumps(profile),
                                                json.dumps(result), json.dumps(metadata), utc_now()))
        db.execute("UPDATE workflow_runs SET status='Completed',finished_at=? WHERE id=?", (utc_now(), run_id))


def fail_run(application_id: int, run_id: str, message: str):
    with connection() as db:
        db.execute("UPDATE applications SET processing_status='Failed',error=? WHERE id=? AND current_run=?",
                   (message, application_id, run_id))
        db.execute("UPDATE workflow_runs SET status='Failed',finished_at=?,error=? WHERE id=?",
                   (utc_now(), message, run_id))


def list_evaluations(application_id: int):
    with connection() as db:
        rows = db.execute('SELECT * FROM evaluations WHERE application_id=? ORDER BY id DESC', (application_id,)).fetchall()
    results = []
    for row in rows:
        result = dict(row)
        for key in ('job_snapshot', 'profile_json', 'result_json', 'metadata_json'):
            result[key] = json.loads(result[key])
        results.append(result)
    return results


def add_review(evaluation_id: int, decision: str, notes: str, expected_revision: int):
    if decision not in ('Needs clarification', 'Shortlist for interview', 'Not proceeding') or len(notes) > 4000:
        raise WorkflowError('Choose a valid review decision and keep notes under 4000 characters.')
    with connection() as db:
        row = db.execute('''SELECT e.job_revision,j.revision,j.status FROM evaluations e
            JOIN applications a ON a.id=e.application_id JOIN jobs j ON j.id=a.job_id WHERE e.id=?''', (evaluation_id,)).fetchone()
        if not row or row['revision'] != expected_revision or row['job_revision'] != expected_revision or row['status'] != 'Draft':
            raise WorkflowError('This evaluation is outdated or its job is archived. Re-evaluate against the current job first.')
        db.execute('INSERT INTO reviews(evaluation_id,decision,notes,created_at) VALUES(?,?,?,?)',
                   (evaluation_id, decision, notes.strip(), utc_now()))


def list_reviews(evaluation_id: int):
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT * FROM reviews WHERE evaluation_id=? ORDER BY id DESC', (evaluation_id,))]


# --------------------------------------------------
# APPLICATION RETRIEVAL SCOPED TO AUTHORIZED JOBS
# --------------------------------------------------

def _validate_job_ids(job_ids) -> list[int]:
    """Validate job IDs supplied by the authorized jobs list."""

    if not isinstance(job_ids, (list, tuple, set)):
        raise ValueError("A valid collection of job IDs is required.")

    valid_ids = []

    for job_id in job_ids:

        if type(job_id) is not int or job_id <= 0:
            raise ValueError("Invalid job ID.")

        if job_id not in valid_ids:
            valid_ids.append(job_id)

    return valid_ids


def list_applications_for_jobs(job_ids: list[int]) -> list[dict]:
    """
    Return application metadata only for authorized job IDs.

    Job IDs must come from the authenticated recruiter's
    owner-scoped job list.
    """

    job_ids = _validate_job_ids(job_ids)

    if not job_ids:
        return []

    placeholders = ",".join("?" for _ in job_ids)

    query = f"""
        SELECT
            a.id,
            a.job_id,
            a.filename,
            a.processing_status,
            a.created_at,
            j.title
        FROM applications a
        JOIN jobs j ON j.id = a.job_id
        WHERE a.job_id IN ({placeholders})
        ORDER BY a.id DESC
    """

    with connection() as db:
        rows = db.execute(query, job_ids).fetchall()

    return [dict(row) for row in rows]


def get_application_for_jobs(
    application_id: int,
    job_ids: list[int],
):
    """
    Retrieve an application's original resume and extraction
    only when its parent job is in the authorized job list.
    """

    if type(application_id) is not int or application_id <= 0:
        raise ValueError("Invalid application ID.")

    job_ids = _validate_job_ids(job_ids)

    if not job_ids:
        return None

    placeholders = ",".join("?" for _ in job_ids)

    query = f"""
        SELECT a.*
        FROM applications a
        JOIN jobs j ON j.id = a.job_id
        WHERE a.id = ?
          AND a.job_id IN ({placeholders})
    """

    with connection() as db:

        row = db.execute(
            query,
            [application_id, *job_ids],
        ).fetchone()

    if not row:
        return None

    result = dict(row)

    result["extraction"] = json.loads(
        result.pop("extraction_json")
    )

    return result
