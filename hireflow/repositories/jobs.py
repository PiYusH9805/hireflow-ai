
"""SQLite persistence for job drafts with recruiter ownership migration.

Existing job records are preserved. The owner_email column is nullable
during this schema-foundation step so legacy records are not silently
assigned to an arbitrary recruiter.

Actual owner-scoped authorization is implemented in subsequent steps.
"""

import json
import os
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from hireflow.schemas.jobs import validate_job


PROJECT_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = Path(
    os.environ.get("HIREFLOW_DATA_DIR", PROJECT_DIR / "data")
)

DATABASE_PATH = DATA_DIR / "hireflow.db"

JOB_FIELDS = (
    "title",
    "department",
    "location",
    "work_mode",
    "employment_type",
    "openings",
    "experience",
    "required_skills",
    "preferred_skills",
    "description",
)


@contextmanager
def connection():
    """Open a SQLite connection with foreign-key enforcement."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    db = sqlite3.connect(
        DATABASE_PATH,
        timeout=10,
    )

    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")

    try:
        with db:
            yield db
    finally:
        db.close()


def _ensure_owner_column(db):
    """
    Add owner_email to existing databases without deleting old records.

    SQLite ALTER TABLE ADD COLUMN is used only when the column is absent.
    """

    columns = {
        row["name"]
        for row in db.execute("PRAGMA table_info(jobs)").fetchall()
    }

    if "owner_email" not in columns:

        db.execute(
            "ALTER TABLE jobs ADD COLUMN owner_email TEXT"
        )

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_jobs_owner_email
        ON jobs(owner_email)
    """)


def init_database():
    """
    Create the jobs table and apply additive schema migrations.

    Legacy records retain their original IDs and data.
    Their owner_email remains NULL until explicitly assigned.
    """

    with connection() as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                title TEXT NOT NULL,

                department TEXT NOT NULL,

                location TEXT NOT NULL,

                work_mode TEXT NOT NULL,

                employment_type TEXT NOT NULL,

                openings INTEGER NOT NULL
                    CHECK(openings > 0),

                experience INTEGER NOT NULL
                    CHECK(experience >= 0),

                required_skills TEXT NOT NULL,

                preferred_skills TEXT NOT NULL,

                description TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'Draft'
                    CHECK(status IN ('Draft', 'Archived')),

                revision INTEGER NOT NULL DEFAULT 1,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                owner_email TEXT
            )
        """)

        # Additive migration: preserve existing job records.
        columns = {
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(jobs)"
            ).fetchall()
        }

        if "owner_email" not in columns:
            db.execute(
                "ALTER TABLE jobs ADD COLUMN owner_email TEXT"
            )

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_owner_email
            ON jobs(owner_email)
        """)


        _ensure_owner_column(db)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )


def job_parameters(values: dict) -> list:
    """Validate and prepare job values for parameterized SQL."""

    job = validate_job(values)

    return [
        json.dumps(job[field], ensure_ascii=False)
        if field.endswith("skills")
        else job[field]
        for field in JOB_FIELDS
    ]


def save_job(
    values: dict,
    job_id: int | None = None,
    revision: int | None = None,
) -> int:
    """Create a job or update an existing draft."""

    parameters = job_parameters(values)

    now = utc_now()

    with connection() as db:

        if job_id is None:

            cursor = db.execute("""
                INSERT INTO jobs (
                    title,
                    department,
                    location,
                    work_mode,
                    employment_type,
                    openings,
                    experience,
                    required_skills,
                    preferred_skills,
                    description,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                *parameters,
                now,
                now,
            ])

            return cursor.lastrowid

        cursor = db.execute("""
            UPDATE jobs SET
                title=?,
                department=?,
                location=?,
                work_mode=?,
                employment_type=?,
                openings=?,
                experience=?,
                required_skills=?,
                preferred_skills=?,
                description=?,
                updated_at=?,
                revision=revision+1

            WHERE id=?
              AND revision=?
              AND status='Draft'
        """, [
            *parameters,
            now,
            job_id,
            revision,
        ])

        if cursor.rowcount != 1:

            raise ValueError(
                "This job changed or was archived. "
                "Reload it before saving."
            )

    return job_id


def list_jobs() -> list[dict]:
    """Return all jobs during the schema-migration stage."""

    with connection() as db:

        rows = db.execute("""
            SELECT *
            FROM jobs
            ORDER BY id DESC
        """).fetchall()

    jobs = []

    for row in rows:

        job = dict(row)

        for field in (
            "required_skills",
            "preferred_skills",
        ):
            job[field] = json.loads(job[field])

        jobs.append(job)

    return jobs


def change_status(
    job_id: int,
    revision: int,
    status: str,
):
    """Change job status while protecting against stale updates."""

    if status not in ("Draft", "Archived"):

        raise ValueError("Invalid job status.")

    with connection() as db:

        cursor = db.execute("""
            UPDATE jobs SET
                status=?,
                updated_at=?,
                revision=revision+1

            WHERE id=?
              AND revision=?
        """, (
            status,
            utc_now(),
            job_id,
            revision,
        ))

        if cursor.rowcount != 1:

            raise ValueError(
                "This job changed. "
                "Reload the page and try again."
            )


# --------------------------------------------------
# SECURE RECRUITER OWNERSHIP
# --------------------------------------------------

def normalize_owner_email(owner_email: str) -> str:
    """
    Validate and normalize the authenticated recruiter email.

    The email must come from verified Google authentication,
    not from an AI-generated response or user chat input.
    """

    if not isinstance(owner_email, str):
        raise ValueError("Authenticated recruiter email is required.")

    email = owner_email.strip().casefold()

    if not email or "@" not in email:
        raise ValueError("A valid recruiter email is required.")

    return email


# --------------------------------------------------
# SAVE JOB WITH RECRUITER OWNERSHIP
# --------------------------------------------------

def save_job_for_owner(
    values: dict,
    owner_email: str,
    job_id: int | None = None,
    revision: int | None = None,
) -> int:
    """
    Create or update a job belonging to one recruiter.

    New jobs are saved as Draft.
    Existing records can only be updated by their owner.
    """

    owner_email = normalize_owner_email(owner_email)

    parameters = job_parameters(values)
    now = utc_now()

    with connection() as db:

        # Create a new recruiter-owned job.
        if job_id is None:

            cursor = db.execute("""
                INSERT INTO jobs (
                    title,
                    department,
                    location,
                    work_mode,
                    employment_type,
                    openings,
                    experience,
                    required_skills,
                    preferred_skills,
                    description,
                    created_at,
                    updated_at,
                    owner_email
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                *parameters,
                now,
                now,
                owner_email,
            ])

            return cursor.lastrowid

        # Update only an existing draft owned by this recruiter.
        if type(job_id) is not int or job_id <= 0:
            raise ValueError("A valid job ID is required.")

        if type(revision) is not int or revision < 1:
            raise ValueError("A valid job revision is required.")

        cursor = db.execute("""
            UPDATE jobs SET
                title=?,
                department=?,
                location=?,
                work_mode=?,
                employment_type=?,
                openings=?,
                experience=?,
                required_skills=?,
                preferred_skills=?,
                description=?,
                updated_at=?,
                revision=revision+1

            WHERE id=?
              AND revision=?
              AND status='Draft'
              AND owner_email=?
        """, [
            *parameters,
            now,
            job_id,
            revision,
            owner_email,
        ])

        if cursor.rowcount != 1:
            raise ValueError(
                "This job does not belong to your account, "
                "was archived, or has changed. Reload it before saving."
            )

    return job_id


# --------------------------------------------------
# LIST ONLY THE RECRUITER'S JOBS
# --------------------------------------------------

def list_jobs_for_owner(owner_email: str) -> list[dict]:
    """Return only jobs belonging to the authenticated recruiter."""

    owner_email = normalize_owner_email(owner_email)

    with connection() as db:

        rows = db.execute("""
            SELECT *
            FROM jobs
            WHERE owner_email=?
            ORDER BY id DESC
        """, (owner_email,)).fetchall()

    jobs = []

    for row in rows:

        job = dict(row)

        for field in (
            "required_skills",
            "preferred_skills",
        ):
            job[field] = json.loads(job[field])

        jobs.append(job)

    return jobs


# --------------------------------------------------
# GET ONE JOB WITH OWNERSHIP CHECK
# --------------------------------------------------

def get_job_for_owner(
    job_id: int,
    owner_email: str,
) -> dict | None:
    """Retrieve a job only when it belongs to the recruiter."""

    if type(job_id) is not int or job_id <= 0:
        raise ValueError("A valid job ID is required.")

    owner_email = normalize_owner_email(owner_email)

    with connection() as db:

        row = db.execute("""
            SELECT *
            FROM jobs
            WHERE id=? AND owner_email=?
        """, (
            job_id,
            owner_email,
        )).fetchone()

    if row is None:
        return None

    job = dict(row)

    for field in (
        "required_skills",
        "preferred_skills",
    ):
        job[field] = json.loads(job[field])

    return job


# --------------------------------------------------
# CHANGE STATUS WITH OWNERSHIP CHECK
# --------------------------------------------------

def change_status_for_owner(
    job_id: int,
    revision: int,
    status: str,
    owner_email: str,
):
    """Archive or restore only a job belonging to the recruiter."""

    if status not in ("Draft", "Archived"):
        raise ValueError("Invalid job status.")

    if type(job_id) is not int or job_id <= 0:
        raise ValueError("A valid job ID is required.")

    if type(revision) is not int or revision < 1:
        raise ValueError("A valid job revision is required.")

    owner_email = normalize_owner_email(owner_email)

    with connection() as db:

        cursor = db.execute("""
            UPDATE jobs SET
                status=?,
                updated_at=?,
                revision=revision+1

            WHERE id=?
              AND revision=?
              AND owner_email=?
        """, (
            status,
            utc_now(),
            job_id,
            revision,
            owner_email,
        ))

        if cursor.rowcount != 1:
            raise ValueError(
                "This job does not belong to your account "
                "or has changed. Reload and try again."
            )
