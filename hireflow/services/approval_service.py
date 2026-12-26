
"""
Approval Service

Handles recruiter approval requests:
- Create approval requests
- List approvals
- Get approval details
- Approve or reject requests

Important:
The recruiter email must come from authenticated application
context, never directly from untrusted user input.
"""

from typing import Optional
from uuid import UUID

from pydantic import ValidationError

from hireflow.schemas.approval import (
    ApprovalRequest,
    ApprovalDecision,
)

from hireflow.repositories.approvals import (
    create_approval,
    get_approval_for_owner,
    list_approvals_for_owner,
    decide_approval_for_owner,
)

from hireflow.repositories.jobs import normalize_owner_email


class ApprovalServiceError(Exception):
    """Raised when an approval service operation fails."""


def _validate_owner_email(owner_email: str) -> str:
    """Validate and normalize recruiter email."""

    if not isinstance(owner_email, str) or not owner_email.strip():
        raise ApprovalServiceError(
            "Authenticated recruiter email is required."
        )

    normalized = normalize_owner_email(owner_email)

    if not normalized:
        raise ApprovalServiceError(
            "Invalid recruiter email."
        )

    return normalized


def create_approval_request(
    action: str,
    owner_email: str,
    description: str,
    job_id: Optional[int] = None,
    application_id: Optional[int] = None,
) -> dict:
    """Create a new approval request for a recruiter."""

    owner = _validate_owner_email(owner_email)

    if not isinstance(action, str) or not action.strip():
        raise ApprovalServiceError("Action is required.")

    if not isinstance(description, str) or not description.strip():
        raise ApprovalServiceError("Description is required.")

    try:
        request = ApprovalRequest(
            action=action.strip(),
            recruiter_email=owner,
            job_id=job_id,
            application_id=application_id,
            description=description.strip(),
            status="pending",
        )

        return create_approval(request, owner)

    except ValidationError as exc:
        raise ApprovalServiceError(
            f"Invalid approval request: {exc}"
        ) from exc

    except ApprovalServiceError:
        raise

    except Exception as exc:
        raise ApprovalServiceError(
            f"Could not create approval request: {exc}"
        ) from exc


def get_my_approval(
    approval_id: UUID,
    owner_email: str,
) -> Optional[dict]:
    """Get one approval belonging to the authenticated recruiter."""

    owner = _validate_owner_email(owner_email)

    try:
        return get_approval_for_owner(
            approval_id,
            owner,
        )

    except Exception as exc:
        raise ApprovalServiceError(
            f"Could not retrieve approval: {exc}"
        ) from exc


def list_my_approvals(
    owner_email: str,
    status: Optional[str] = None,
    limit: int = 100,
) -> list:
    """List approval requests belonging to a recruiter."""

    owner = _validate_owner_email(owner_email)

    try:
        return list_approvals_for_owner(
            owner,
            status=status,
            limit=limit,
        )

    except Exception as exc:
        raise ApprovalServiceError(
            f"Could not list approvals: {exc}"
        ) from exc


def decide_my_approval(
    approval_id: UUID,
    decision: str,
    owner_email: str,
    comment: Optional[str] = None,
) -> dict:
    """Approve or reject a pending approval request."""

    owner = _validate_owner_email(owner_email)

    if decision not in ("approved", "rejected"):
        raise ApprovalServiceError(
            "Decision must be 'approved' or 'rejected'."
        )

    try:
        approval_decision = ApprovalDecision(
            approval_id=approval_id,
            decision=decision,
            decided_by=owner,
            comment=comment,
        )

        return decide_approval_for_owner(
            str(approval_id),
            approval_decision,
            owner,
        )

    except ValidationError as exc:
        raise ApprovalServiceError(
            f"Invalid approval decision: {exc}"
        ) from exc

    except ApprovalServiceError:
        raise

    except Exception as exc:
        raise ApprovalServiceError(
            f"Could not update approval: {exc}"
        ) from exc
