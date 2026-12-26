
"""
HireFlow AI - Job Action Agent

Generates job descriptions and saves them
only after explicit recruiter approval.
"""

from hireflow.agents.jd_agent import (
    ask_agent,
    draft_values,
)

from hireflow.repositories.jobs import (
    save_job_for_owner,
    normalize_owner_email,
)

from hireflow.schemas.jd import (
    AgentReply,
    JobDraft,
)


# --------------------------------------------------
# 1. GENERATE JOB DESCRIPTION
# --------------------------------------------------

def generate_job_draft(
    history: list[dict],
    request: str,
) -> AgentReply:

    if not isinstance(request, str) or not request.strip():
        raise ValueError("Please describe the job requirement.")

    if len(request) > 6000:
        raise ValueError("Job request cannot exceed 6000 characters.")

    if not isinstance(history, list):
        raise ValueError("Invalid JD conversation history.")

    return ask_agent(
        history=history,
        request=request,
    )


# --------------------------------------------------
# 2. SAVE APPROVED JOB DESCRIPTION
# --------------------------------------------------

def save_approved_job_draft(
    draft: JobDraft,
    owner_email: str,
) -> int:
    """
    Save a generated JD as a recruiter-owned Draft.

    This function must only be called after the recruiter
    explicitly approves the preview.
    """

    if not isinstance(draft, JobDraft):
        raise ValueError("A valid job description is required.")

    owner_email = normalize_owner_email(owner_email)

    # Convert skill lists into the format expected by
    # the existing job validation and repository functions.
    values = draft_values(draft)

    # Save as Draft under the authenticated recruiter.
    job_id = save_job_for_owner(
        values=values,
        owner_email=owner_email,
    )

    return job_id
