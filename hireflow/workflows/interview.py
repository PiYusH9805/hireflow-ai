"""Human shortlist → interview agent → persistent draft → separate human approval."""
from langsmith import tracing_context
from hireflow.agents.interview_agent import prepare_interview
from hireflow.repositories import applications, interviews, jobs
from hireflow.schemas.resumes import WorkflowError


def create_interview(application_id, duration, proposed_slot, meeting_details, owner_email=None):
    if duration not in (30,45,60,90):
        raise WorkflowError('Choose a 30, 45, 60 or 90 minute interview.')
    if not proposed_slot.strip() or not meeting_details.strip() or len(proposed_slot)>300 or len(meeting_details)>1000:
        raise WorkflowError('Enter a proposed date/time with timezone and meeting details.')
    if owner_email is not None:
        owner = jobs.normalize_owner_email(owner_email)
        owned_jobs = jobs.list_jobs_for_owner(owner)
        authorized_job_ids = [item['id'] for item in owned_jobs]
        app = applications.get_application_for_jobs(
            application_id, authorized_job_ids
        )
        if app is None:
            raise WorkflowError('Application not found or access denied.')
        job = jobs.get_job_for_owner(app['job_id'], owner)
        if job is None:
            raise WorkflowError('The associated job is unavailable or unauthorized.')
    else:
        # Backward-compatible test/local path. The application UI always
        # supplies a verified recruiter identity.
        app = applications.get_application(application_id)
        job = next(
            (item for item in jobs.list_jobs() if item['id'] == app['job_id']),
            None,
        )
        if job is None:
            raise WorkflowError('The associated job could not be found.')

    evaluations=applications.list_evaluations(application_id)
    if not evaluations:
        raise WorkflowError('Evaluate and shortlist this application first.')
    evaluation=evaluations[0]
    if owner_email is not None:
        review_id=interviews.eligible_review_for_owner(evaluation['id'], owner)
    else:
        review_id=interviews.eligible_review(evaluation['id'])
    with tracing_context(enabled=False):
        plan,metadata=prepare_interview(job,evaluation,app['extraction']['blocks'],duration)
    logistics=dict(duration=duration,proposed_slot=proposed_slot.strip(),meeting_details=meeting_details.strip())
    # Logistics are supplied by the user, not invented by the model.
    invitation=(f"Subject: Interview invitation — {job['title']}\n\nHello,\n\n"
        f"We would like to invite you to an interview for the {job['title']} role.\n"
        f"Proposed date/time: {logistics['proposed_slot']}\nDuration: {duration} minutes\n"
        f"Meeting details: {logistics['meeting_details']}\n\n"
        "Please confirm whether this proposed time works for you, or suggest alternatives.\n\n"
        "Thank you,\nRecruitment team")
    return interviews.save_plan(
        evaluation['id'], review_id, plan, logistics, metadata, invitation,
        owner_email=owner_email,
    )
