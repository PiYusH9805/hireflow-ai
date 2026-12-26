
"""
HireFlow AI - Candidate Comparison Service

Compares candidates using their existing screening
evaluations for a recruiter-owned job.

No automatic ranking or hiring decisions are made.
"""

from hireflow.repositories import applications, jobs

from hireflow.schemas.comparison import (
    CandidateComparisonAssessment,
    ComparisonCandidate,
    CriterionComparison,
    CandidateComparisonResult,
)

from hireflow.schemas.resumes import WorkflowError


# --------------------------------------------------
# 1. GET LATEST VALID EVALUATION
# --------------------------------------------------

def get_latest_valid_evaluation(
    application_id: int,
    current_revision: int,
):
    """Return the newest evaluation for the current job revision."""

    evaluations = applications.list_evaluations(
        application_id
    )

    for evaluation in evaluations:

        if evaluation.get("job_revision") == current_revision:
            return evaluation

    return None


# --------------------------------------------------
# 2. PREPARE ONE CANDIDATE
# --------------------------------------------------

def prepare_candidate(
    application: dict,
    evaluation: dict,
) -> ComparisonCandidate:
    """Convert saved screening results into comparison data."""

    result = evaluation.get("result_json", {})

    if not isinstance(result, dict):
        raise WorkflowError("Invalid screening result found.")

    raw_assessments = result.get("assessments", [])

    if not isinstance(raw_assessments, list):
        raise WorkflowError("Invalid candidate assessments found.")

    assessments = []

    for item in raw_assessments:

        if not isinstance(item, dict):
            raise WorkflowError("Invalid assessment entry found.")

        try:
            assessment = CandidateComparisonAssessment(
                criterion_id=item.get("criterion_id"),
                status=item.get("status"),
                explanation=item.get("explanation"),
                evidence=item.get("evidence", []),
            )

        except (ValueError, TypeError) as error:
            raise WorkflowError(
                "A candidate assessment contains invalid data."
            ) from error

        assessments.append(assessment)

    return ComparisonCandidate(
        application_id=application["id"],
        candidate_label=f"Candidate #{application['id']}",
        assessments=assessments,
    )


# --------------------------------------------------
# 3. BUILD CRITERION-WISE COMPARISON
# --------------------------------------------------

def build_criteria_comparison(
    candidates: list[ComparisonCandidate],
    criteria: list[dict],
) -> list[CriterionComparison]:
    """Compare candidate assessment statuses criterion by criterion."""

    comparison = []

    for criterion in criteria:

        if not isinstance(criterion, dict):
            continue

        criterion_id = str(criterion.get("id", "")).strip()

        if not criterion_id:
            continue

        criterion_name = str(
            criterion.get("label")
            or criterion.get("name")
            or criterion.get("description")
            or criterion.get("text")
            or criterion_id
        )

        candidate_statuses = {}

        for candidate in candidates:

            matching_assessment = next(
                (
                    assessment
                    for assessment in candidate.assessments
                    if assessment.criterion_id == criterion_id
                ),
                None,
            )

            if matching_assessment:

                candidate_statuses[
                    str(candidate.application_id)
                ] = matching_assessment.status

        comparison.append(
            CriterionComparison(
                criterion_id=criterion_id,
                criterion_name=criterion_name,
                candidate_statuses=candidate_statuses,
            )
        )

    return comparison


# --------------------------------------------------
# 4. MAIN COMPARISON SERVICE
# --------------------------------------------------

def compare_candidates_for_owner(
    job_id: int,
    owner_email: str,
) -> CandidateComparisonResult:
    """
    Compare evaluated candidates belonging to an
    authenticated recruiter's job.

    Only evaluations matching the current job revision
    are included.
    """

    if type(job_id) is not int or job_id <= 0:
        raise WorkflowError("Invalid job ID.")

    owner_email = jobs.normalize_owner_email(
        owner_email
    )

    # Verify recruiter ownership.
    job = jobs.get_job_for_owner(
        job_id,
        owner_email,
    )

    if not job:
        raise WorkflowError(
            "Job not found or access denied."
        )

    # Retrieve applications belonging to this job only.
    job_applications = applications.list_applications_for_jobs(
        [job_id]
    )

    candidates = []
    limitations = []
    valid_evaluations = []

    # Collect current evaluations.
    for application in job_applications:

        evaluation = get_latest_valid_evaluation(
            application["id"],
            job["revision"],
        )

        if evaluation is None:

            limitations.append(
                f"Candidate #{application['id']} has no "
                "current screening evaluation."
            )

            continue

        try:

            candidate = prepare_candidate(
                application,
                evaluation,
            )

            candidates.append(candidate)
            valid_evaluations.append(evaluation)

        except WorkflowError:

            limitations.append(
                f"Candidate #{application['id']} has "
                "invalid screening assessment data."
            )

    if len(candidates) < 2:

        raise WorkflowError(
            "At least two candidates with valid current "
            "screening evaluations are required. "
            + " ".join(limitations)
        )

    # Get criterion definitions from the first valid evaluation.
    first_result = valid_evaluations[0].get(
        "result_json",
        {},
    )

    criteria = first_result.get("criteria", [])

    if not isinstance(criteria, list):
        criteria = []

    criteria_comparison = build_criteria_comparison(
        candidates,
        criteria,
    )

    if not criteria_comparison:

        limitations.append(
            "Criterion definitions were unavailable. "
            "Candidate assessments are still included."
        )

    return CandidateComparisonResult(
        job_id=job["id"],
        job_title=job["title"],
        candidates=candidates,
        criteria_comparison=criteria_comparison,
        limitations=limitations,
        approval_required=False,
    )
