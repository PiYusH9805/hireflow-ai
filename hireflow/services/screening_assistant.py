
"""
HireFlow AI - Batch Screening Assistant Service

Responsibilities:
1. Verify recruiter ownership.
2. Prepare a screening preview.
3. Identify eligible applications.
4. Run approved screening sequentially.
5. Return a safe processing summary.

No candidate is automatically accepted or rejected.
"""

from hireflow.repositories import applications, jobs

from hireflow.workflows.screening import (
    run_screening_for_owner,
)

from hireflow.schemas.resumes import WorkflowError

from hireflow.core.azure import safe_error


# --------------------------------------------------
# 1. SCREENING CONFIGURATION
# --------------------------------------------------

ELIGIBLE_STATUSES = {
    "Uploaded",
    "Failed",
}

MAX_BATCH_SIZE = 100


# --------------------------------------------------
# 2. PREPARE SCREENING PREVIEW
# --------------------------------------------------

def prepare_job_screening(
    job_id: int,
    owner_email: str,
) -> dict:
    """
    Prepare a preview without accessing resume contents
    or sending any data to Azure.

    Only Uploaded and Failed applications are eligible.
    Already processed or currently processing records
    are skipped.
    """

    if type(job_id) is not int or job_id <= 0:
        raise ValueError("A valid job ID is required.")

    owner_email = jobs.normalize_owner_email(
        owner_email
    )

    # Retrieve only this recruiter's jobs.
    owned_jobs = jobs.list_jobs_for_owner(
        owner_email
    )

    selected_job = next(
        (
            job for job in owned_jobs
            if job["id"] == job_id
        ),
        None,
    )

    if selected_job is None:
        raise WorkflowError(
            "Job not found or you are not authorized "
            "to access this job."
        )

    if selected_job["status"] == "Archived":
        raise WorkflowError(
            "Restore this job before screening applications."
        )

    # Fetch metadata only for this authorized job.
    records = applications.list_applications_for_jobs(
        [job_id]
    )

    eligible_ids = []
    skipped_counts = {}

    for record in records:

        status = record["processing_status"]

        if status in ELIGIBLE_STATUSES:
            eligible_ids.append(record["id"])

        else:
            skipped_counts[status] = (
                skipped_counts.get(status, 0) + 1
            )

    if len(eligible_ids) > MAX_BATCH_SIZE:
        raise WorkflowError(
            f"This batch contains more than {MAX_BATCH_SIZE} "
            "eligible resumes. Process a smaller batch."
        )

    return {
        "job_id": job_id,
        "job_title": selected_job["title"],
        "total_applications": len(records),
        "eligible_application_ids": eligible_ids,
        "eligible_count": len(eligible_ids),
        "skipped_counts": skipped_counts,
        "approval_required": True,
    }


# --------------------------------------------------
# 3. EXECUTE APPROVED SCREENING
# --------------------------------------------------

def run_job_screening(
    job_id: int,
    owner_email: str,
    application_ids: list[int],
) -> dict:
    """
    Execute screening only after explicit recruiter approval.

    The application IDs are revalidated against the
    recruiter's currently authorized job records.
    """

    owner_email = jobs.normalize_owner_email(
        owner_email
    )

    if not isinstance(application_ids, list):
        raise ValueError(
            "A valid application ID list is required."
        )

    if not application_ids:
        raise WorkflowError(
            "There are no applications selected for screening."
        )

    if len(application_ids) > MAX_BATCH_SIZE:
        raise WorkflowError(
            "The selected screening batch is too large."
        )

    if any(
        type(item) is not int or item <= 0
        for item in application_ids
    ):
        raise ValueError(
            "All application IDs must be positive integers."
        )

    if len(application_ids) != len(set(application_ids)):
        raise ValueError(
            "Duplicate application IDs are not allowed."
        )

    # Recheck ownership and eligibility immediately
    # before executing any AI processing.
    preview = prepare_job_screening(
        job_id,
        owner_email,
    )

    eligible_ids = set(
        preview["eligible_application_ids"]
    )

    if not set(application_ids).issubset(eligible_ids):
        raise WorkflowError(
            "One or more applications are no longer eligible. "
            "Refresh the screening preview."
        )

    completed = []
    failed = []

    # Process sequentially to avoid unnecessary parallel
    # database writes and duplicate processing conflicts.
    for application_id in application_ids:

        try:

            run_screening_for_owner(
                application_id,
                owner_email,
            )

            completed.append(application_id)

        except Exception as error:

            failed.append({
                "application_id": application_id,
                "message": safe_error(error),
            })

    return {
        "job_id": job_id,
        "job_title": preview["job_title"],
        "attempted": len(application_ids),
        "completed_count": len(completed),
        "failed_count": len(failed),
        "completed_application_ids": completed,
        "failed_applications": failed,
    }
