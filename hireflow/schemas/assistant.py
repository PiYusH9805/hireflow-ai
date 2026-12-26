
"""
HireFlow AI - Assistant Schemas

Defines structured intent, assistant responses,
job draft previews, screening previews and
candidate comparison results.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from hireflow.schemas.jd import JobDraft

from hireflow.schemas.comparison import (
    CandidateComparisonResult,
)


# --------------------------------------------------
# 1. SUPPORTED ASSISTANT INTENTS
# --------------------------------------------------

AssistantIntentName = Literal[
    "list_jobs",
    "get_job_details",
    "get_application_status",
    "create_job",
    "update_job",
    "publish_job",
    "screen_candidates",
    "compare_candidates",
    "create_assessment",
    "send_assessment",
    "draft_email",
    "draft_offer",
    "onboarding_checklist",
    "send_email",
    "schedule_interview",
    "prepare_interview",
    "get_interview_schedule",
    "generate_hiring_report",
    "review_application_counts",
    "general_question",
    "unsupported",
]


# --------------------------------------------------
# 2. INTENT RESULT
# --------------------------------------------------

class AssistantIntentResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    intent: AssistantIntentName

    confidence: float = Field(
        ge=0.0,
        le=1.0,
    )

    job_id: int | None = Field(
        default=None,
        gt=0,
    )

    include_archived: bool = False

    needs_clarification: bool = False

    clarification_question: str | None = Field(
        default=None,
        max_length=500,
    )

    reason: str = Field(
        default="",
        max_length=1000,
    )


# --------------------------------------------------
# 3. SCREENING PREVIEW
# --------------------------------------------------

class ScreeningPreview(BaseModel):
    """
    Safe summary of a proposed batch screening operation.

    Candidate personal information and resume contents
    are not included in this preview.
    """

    model_config = ConfigDict(extra="forbid")

    job_id: int = Field(gt=0)

    job_title: str = Field(
        min_length=1,
        max_length=200,
    )

    total_applications: int = Field(
        ge=0,
    )

    eligible_application_ids: list[int] = Field(
        default_factory=list,
    )

    eligible_count: int = Field(
        ge=0,
    )

    skipped_counts: dict[str, int] = Field(
        default_factory=dict,
    )

    approval_required: bool = True


# --------------------------------------------------
# 4. CENTRAL ASSISTANT RESPONSE
# --------------------------------------------------

class AssistantResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    message: str = Field(
        min_length=1,
        max_length=5000,
    )

    intent: AssistantIntentName

    success: bool = False

    needs_approval: bool = False

    # Optional navigation to an existing reviewed workflow screen.
    next_page: Literal["Interviews", "Scheduling", "Manage jobs", "Recruiter email", "Offer & onboarding"] | None = None
    application_id: int | None = Field(default=None, gt=0)
    email_draft: dict[str, str] | None = None

    # Generated JD preview.
    draft: JobDraft | None = None

    # Batch screening preview.
    screening_preview: ScreeningPreview | None = None

    # Candidate comparison result.
    comparison_result: CandidateComparisonResult | None = None

    # Internal JD conversation state.
    jd_agent_history: list[dict[str, str]] = Field(
        default_factory=list,
        exclude=True,
    )
