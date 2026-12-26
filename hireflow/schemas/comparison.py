
"""
HireFlow AI - Candidate Comparison Schemas

Defines structured output for comparing candidates
using their existing screening assessments.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# 1. CANDIDATE ASSESSMENT
# --------------------------------------------------

class CandidateComparisonAssessment(BaseModel):

    model_config = ConfigDict(extra="forbid")

    criterion_id: str = Field(
        min_length=1,
        max_length=100,
    )

    status: Literal[
        "supported",
        "partial",
        "unverified",
        "contradicted",
    ]

    explanation: str = Field(
        min_length=1,
        max_length=2000,
    )

    evidence: list[dict[str, str]] = Field(
        default_factory=list,
    )


# --------------------------------------------------
# 2. CANDIDATE DETAILS
# --------------------------------------------------

class ComparisonCandidate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    application_id: int = Field(gt=0)

    candidate_label: str = Field(
        min_length=1,
        max_length=100,
    )

    assessments: list[CandidateComparisonAssessment] = Field(
        default_factory=list,
    )


# --------------------------------------------------
# 3. CRITERION-WISE COMPARISON
# --------------------------------------------------

class CriterionComparison(BaseModel):

    model_config = ConfigDict(extra="forbid")

    criterion_id: str = Field(
        min_length=1,
        max_length=100,
    )

    criterion_name: str = Field(
        min_length=1,
        max_length=300,
    )

    candidate_statuses: dict[str, Literal[
        "supported",
        "partial",
        "unverified",
        "contradicted",
    ]] = Field(
        default_factory=dict,
    )


# --------------------------------------------------
# 4. COMPLETE COMPARISON RESULT
# --------------------------------------------------

class CandidateComparisonResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    job_id: int = Field(gt=0)

    job_title: str = Field(
        min_length=1,
        max_length=200,
    )

    candidates: list[ComparisonCandidate] = Field(
        min_length=2,
        max_length=100,
    )

    criteria_comparison: list[CriterionComparison] = Field(
        default_factory=list,
    )

    limitations: list[str] = Field(
        default_factory=list,
    )

    approval_required: bool = False
