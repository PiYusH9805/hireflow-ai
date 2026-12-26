
"""
HireFlow AI - Agent Action Schemas

Defines validated actions that can be requested
by the central recruitment assistant.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


AgentActionType = Literal[
    "create_job",
    "update_job",
    "publish_job",
    "list_jobs",
    "get_job_details",
    "screen_candidates",
    "compare_candidates",
    "create_assessment",
    "send_assessment",
    "draft_email",
    "send_email",
    "schedule_interview",
    "get_interview_schedule",
    "generate_hiring_report",
]


class AgentActionRequest(BaseModel):
    """Validated request for a recruitment agent."""

    model_config = ConfigDict(extra="forbid")

    action: AgentActionType

    job_id: int | None = Field(
        default=None,
        gt=0,
    )

    application_id: int | None = Field(
        default=None,
        gt=0,
    )

    candidate_ids: list[int] = Field(
        default_factory=list,
        max_length=100,
    )

    parameters: dict[str, Any] = Field(
        default_factory=dict,
    )

    approval_required: bool = True


class AgentActionResult(BaseModel):
    """Standard result returned by an agent."""

    model_config = ConfigDict(extra="forbid")

    action: AgentActionType

    success: bool

    message: str = Field(
        min_length=1,
        max_length=2000,
    )

    data: dict[str, Any] = Field(
        default_factory=dict,
    )

    approval_required: bool = True

    error_code: str | None = Field(
        default=None,
        max_length=100,
    )
