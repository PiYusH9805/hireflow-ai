
"""
HireFlow AI - Human Approval Schemas

Defines structured approval requests and decisions.
"""

from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


ApprovalStatus = Literal[
    "pending",
    "approved",
    "rejected",
    "expired",
]


class ApprovalRequest(BaseModel):
    """Approval request created before a sensitive action."""

    model_config = ConfigDict(extra="forbid")

    approval_id: UUID = Field(default_factory=uuid4)

    action: str = Field(
        min_length=1,
        max_length=100,
    )

    recruiter_email: str = Field(
        min_length=3,
        max_length=320,
    )

    job_id: int | None = Field(
        default=None,
        gt=0,
    )

    application_id: int | None = Field(
        default=None,
        gt=0,
    )

    description: str = Field(
        min_length=1,
        max_length=2000,
    )

    status: ApprovalStatus = "pending"

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @field_validator("action", "recruiter_email", "description")
    @classmethod
    def validate_non_empty_strings(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty.")

        return value


class ApprovalDecision(BaseModel):
    """Decision submitted by an authenticated recruiter."""

    model_config = ConfigDict(extra="forbid")

    approval_id: UUID

    decision: Literal[
        "approved",
        "rejected",
    ]

    decided_by: str = Field(
        min_length=3,
        max_length=320,
    )

    comment: str | None = Field(
        default=None,
        max_length=1000,
    )

    decided_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @field_validator("decided_by")
    @classmethod
    def validate_decided_by(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Recruiter identity cannot be empty.")

        return value

    @field_validator("comment")
    @classmethod
    def normalize_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        return value or None
