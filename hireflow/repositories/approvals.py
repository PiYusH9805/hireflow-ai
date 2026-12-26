
"""
HireFlow AI - Approval Repository

Stores and manages human approval requests using SQLite.
All operations are scoped to the authenticated recruiter.
"""

from typing import Any

from pydantic import ValidationError

from hireflow.repositories.jobs import (
    connection,
    normalize_owner_email,
)

from hireflow.schemas.approval import (
    ApprovalRequest,
    ApprovalDecision,
)


class ApprovalRepositoryError(Exception):
    """Raised when an approval repository operation fails."""


def init_approvals() -> None:
    """Create the approvals table if it does not exist."""

    with connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                recruiter_email TEXT NOT NULL,
                job_id INTEGER,
                application_id INTEGER,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                decided_by TEXT,
                decision_comment TEXT,
                decided_at TEXT,
                CHECK (
                    status IN (
                        'pending',
                        'approved',
                        'rejected',
                        'expired'
                    )
                )
            )
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_approvals_owner_status
            ON approvals(recruiter_email, status)
            """
        )


def _validate_related_record_ownership(
    conn,
    owner_email: str,
    job_id: int | None,
    application_id: int | None,
) -> None:
    """Ensure approval references only records owned by this recruiter."""

    if job_id is not None:
        job = conn.execute(
            "SELECT id FROM jobs WHERE id = ? AND owner_email = ?",
            (job_id, owner_email),
        ).fetchone()
        if job is None:
            raise ApprovalRepositoryError(
                "The selected job does not belong to this recruiter."
            )

    if application_id is not None:
        application = conn.execute(
            """
            SELECT a.id, a.job_id
            FROM applications AS a
            JOIN jobs AS j ON j.id = a.job_id
            WHERE a.id = ? AND j.owner_email = ?
            """,
            (application_id, owner_email),
        ).fetchone()
        if application is None:
            raise ApprovalRepositoryError(
                "The selected application does not belong to this recruiter."
            )
        if job_id is not None and int(application["job_id"]) != job_id:
            raise ApprovalRepositoryError(
                "The application does not belong to the selected job."
            )


def create_approval(
    request: ApprovalRequest,
    owner_email: str,
) -> ApprovalRequest:
    """Create an approval request for its authenticated owner."""

    if not isinstance(request, ApprovalRequest):
        raise ApprovalRepositoryError(
            "A valid ApprovalRequest is required."
        )

    owner = normalize_owner_email(owner_email)

    request_owner = normalize_owner_email(
        request.recruiter_email
    )

    if owner != request_owner:
        raise ApprovalRepositoryError(
            "Approval request owner does not match recruiter."
        )

    try:
        with connection() as conn:
            _validate_related_record_ownership(
                conn,
                owner,
                request.job_id,
                request.application_id,
            )
            conn.execute(
                """
                INSERT INTO approvals (
                    approval_id,
                    action,
                    recruiter_email,
                    job_id,
                    application_id,
                    description,
                    status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(request.approval_id),
                    request.action,
                    owner,
                    request.job_id,
                    request.application_id,
                    request.description,
                    "pending",
                    request.created_at.isoformat(),
                ),
            )

    except Exception as error:
        raise ApprovalRepositoryError(
            "Could not create approval request."
        ) from error

    return request.model_copy(
        update={
            "recruiter_email": owner,
            "status": "pending",
        }
    )


def get_approval_for_owner(
    approval_id: str,
    owner_email: str,
) -> dict[str, Any] | None:
    """Retrieve one approval belonging to the recruiter."""

    owner = normalize_owner_email(owner_email)

    with connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM approvals
            WHERE approval_id = ?
              AND recruiter_email = ?
            """,
            (str(approval_id), owner),
        ).fetchone()

    return dict(row) if row else None


def list_approvals_for_owner(
    owner_email: str,
    status: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List approval requests belonging to one recruiter."""

    owner = normalize_owner_email(owner_email)

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ApprovalRepositoryError(
            "Limit must be an integer."
        )

    if not 1 <= limit <= 500:
        raise ApprovalRepositoryError(
            "Limit must be between 1 and 500."
        )

    allowed_statuses = {
        "pending",
        "approved",
        "rejected",
        "expired",
    }

    if status is not None and status not in allowed_statuses:
        raise ApprovalRepositoryError(
            "Invalid approval status."
        )

    with connection() as conn:
        if status:
            rows = conn.execute(
                """
                SELECT *
                FROM approvals
                WHERE recruiter_email = ?
                  AND status = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (owner, status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT *
                FROM approvals
                WHERE recruiter_email = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (owner, limit),
            ).fetchall()

    return [dict(row) for row in rows]


def decide_approval_for_owner(
    approval_id: str,
    decision: ApprovalDecision,
    owner_email: str,
) -> dict[str, Any]:
    """
    Record an approval decision.

    The authenticated recruiter must own the request.
    Only pending requests can be decided.
    """

    if not isinstance(decision, ApprovalDecision):
        raise ApprovalRepositoryError(
            "A valid ApprovalDecision is required."
        )

    owner = normalize_owner_email(owner_email)

    decision_owner = normalize_owner_email(
        decision.decided_by
    )

    if owner != decision_owner:
        raise ApprovalRepositoryError(
            "Decision identity does not match recruiter."
        )

    if str(decision.approval_id) != str(approval_id):
        raise ApprovalRepositoryError(
            "Approval ID mismatch."
        )

    with connection() as conn:
        cursor = conn.execute(
            """
            UPDATE approvals
            SET
                status = ?,
                decided_by = ?,
                decision_comment = ?,
                decided_at = ?
            WHERE approval_id = ?
              AND recruiter_email = ?
              AND status = 'pending'
            """,
            (
                decision.decision,
                owner,
                decision.comment,
                decision.decided_at.isoformat(),
                str(approval_id),
                owner,
            ),
        )

        if cursor.rowcount != 1:
            raise ApprovalRepositoryError(
                "Approval not found, not owned by recruiter, "
                "or already decided."
            )

        row = conn.execute(
            """
            SELECT *
            FROM approvals
            WHERE approval_id = ?
              AND recruiter_email = ?
            """,
            (str(approval_id), owner),
        ).fetchone()

    return dict(row)


def get_pending_approval_count(
    owner_email: str,
) -> int:
    """Return the recruiter's pending approval count."""

    owner = normalize_owner_email(owner_email)

    with connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM approvals
            WHERE recruiter_email = ?
              AND status = 'pending'
            """,
            (owner,),
        ).fetchone()

    return int(row["total"])
