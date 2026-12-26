
"""
HireFlow AI - Action Approval Policy

Central policy for determining which recruitment
actions require explicit recruiter approval.
"""

from dataclasses import dataclass


class ActionPolicyError(Exception):
    """Raised when an action is invalid."""


@dataclass(frozen=True)
class ActionPolicy:
    action: str
    approval_required: bool
    reason: str


# Actions that require explicit human approval.
APPROVAL_REQUIRED_ACTIONS = {
    "screen_candidates": (
        "Recruiter must approve candidate screening execution."
    ),
    "publish_job": (
        "Recruiter must approve publishing the job."
    ),
    "update_job": (
        "Recruiter must approve job modifications."
    ),
    "send_assessment": (
        "Recruiter must approve sending assessments."
    ),
    "send_email": (
        "Recruiter must approve sending emails."
    ),
    "schedule_interview": (
        "Recruiter must approve interview scheduling."
    ),
}

# Actions that can run without additional approval.
AUTOMATIC_ACTIONS = {
    "list_jobs",
    "get_job_details",
    "get_application_status",
    "compare_candidates",
    "get_interview_schedule",
    "generate_hiring_report",
    "draft_email",
}


def normalize_action(action: str) -> str:
    """Normalize and validate an action name."""

    if not isinstance(action, str) or not action.strip():
        raise ActionPolicyError(
            "Action name must be a non-empty string."
        )

    return action.strip().lower()


def get_action_policy(action: str) -> ActionPolicy:
    """Return the approval policy for an action."""

    normalized = normalize_action(action)

    if normalized in APPROVAL_REQUIRED_ACTIONS:
        return ActionPolicy(
            action=normalized,
            approval_required=True,
            reason=APPROVAL_REQUIRED_ACTIONS[normalized],
        )

    if normalized in AUTOMATIC_ACTIONS:
        return ActionPolicy(
            action=normalized,
            approval_required=False,
            reason="No additional approval is required.",
        )

    raise ActionPolicyError(
        f"No approval policy defined for action: {normalized}"
    )


def requires_approval(action: str) -> bool:
    """Check whether an action requires recruiter approval."""

    return get_action_policy(action).approval_required
