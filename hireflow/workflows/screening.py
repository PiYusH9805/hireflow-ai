
"""
HireFlow AI - Secure Resume Screening Workflow

Pipeline:
1. Verify recruiter ownership.
2. Retrieve authorized application.
3. Retrieve associated job.
4. Parse resume.
5. Retrieve supporting evidence.
6. Match candidate against job criteria.
7. Store evaluation for human review.

The workflow never makes an automatic hiring decision.
"""

from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langsmith import tracing_context

from hireflow.agents.resume_agent import parse_resume
from hireflow.agents.matching_agent import (
    build_criteria,
    match_candidate,
)

from hireflow.services.retrieval import retrieve_evidence

from hireflow.repositories import applications, jobs

from hireflow.core.azure import safe_error

from hireflow.schemas.resumes import WorkflowError


# --------------------------------------------------
# 1. WORKFLOW STATE
# --------------------------------------------------

class ScreeningState(TypedDict, total=False):

    blocks: list[dict]
    job: dict
    profile: dict
    result: dict
    retrieved: dict
    metadata: dict


# --------------------------------------------------
# 2. RESUME PARSING
# --------------------------------------------------

def parse_step(state: ScreeningState):

    profile, metadata = parse_resume(
        state["blocks"]
    )

    return {
        "profile": profile.model_dump(),
        "metadata": {
            "parser": metadata,
            "pipeline_version": "0.4.0",
        },
    }


# --------------------------------------------------
# 3. EVIDENCE RETRIEVAL
# --------------------------------------------------

def retrieve_step(state: ScreeningState):

    criteria = build_criteria(
        state["job"]
    )

    retrieved, metadata = retrieve_evidence(
        state["blocks"],
        criteria,
    )

    return {
        "retrieved": retrieved,
        "metadata": {
            **state["metadata"],
            "retrieval": metadata,
        },
    }


# --------------------------------------------------
# 4. CANDIDATE MATCHING
# --------------------------------------------------

def match_step(state: ScreeningState):

    result, metadata, criteria = match_candidate(
        state["job"],
        state["profile"],
        state["blocks"],
        state["retrieved"],
    )

    return {
        "result": {
            **result.model_dump(),
            "criteria": criteria,
        },
        "metadata": {
            **state["metadata"],
            "matcher": metadata,
        },
    }


# --------------------------------------------------
# 5. BUILD SCREENING GRAPH
# --------------------------------------------------

def build_graph():

    graph = StateGraph(ScreeningState)

    graph.add_node(
        "parse_resume",
        parse_step,
    )

    graph.add_node(
        "retrieve_evidence",
        retrieve_step,
    )

    graph.add_node(
        "assess_criteria",
        match_step,
    )

    graph.add_edge(
        START,
        "parse_resume",
    )

    graph.add_edge(
        "parse_resume",
        "retrieve_evidence",
    )

    graph.add_edge(
        "retrieve_evidence",
        "assess_criteria",
    )

    graph.add_edge(
        "assess_criteria",
        END,
    )

    return graph.compile()


# --------------------------------------------------
# 6. INTERNAL SCREENING EXECUTION
# --------------------------------------------------

def _execute_screening(
    application_id: int,
    application: dict,
    job: dict,
):
    """
    Execute the existing screening pipeline.

    Application and job records must already have
    passed the required authorization checks.
    """

    if not job or job["status"] == "Archived":

        raise WorkflowError(
            "Restore this job before processing its applications."
        )

    run_id = applications.begin_run(
        application_id
    )

    try:

        # Prevent resume contents from entering optional
        # external LangSmith tracing.
        with tracing_context(enabled=False):

            state = build_graph().invoke({
                "blocks": application["extraction"]["blocks"],
                "job": job,
            })

        state["metadata"]["extraction_warnings"] = (
            application["extraction"]["warnings"]
        )

        applications.finish_run(
            application_id,
            run_id,
            job,
            state["profile"],
            state["result"],
            state["metadata"],
        )

        return state["result"]

    except Exception as error:

        message = safe_error(error)

        applications.fail_run(
            application_id,
            run_id,
            message,
        )

        raise WorkflowError(message) from None


# --------------------------------------------------
# 7. LEGACY SCREENING ENTRY POINT
# --------------------------------------------------

def run_screening(application_id: int):
    """
    Existing local workflow entry point.

    Retained for backward compatibility with existing tests
    and controlled legacy workflows.
    """

    application = applications.get_application(
        application_id
    )

    job = next(
        (
            item
            for item in jobs.list_jobs()
            if item["id"] == application["job_id"]
        ),
        None,
    )

    return _execute_screening(
        application_id,
        application,
        job,
    )


# --------------------------------------------------
# 8. OWNER-SCOPED SCREENING ENTRY POINT
# --------------------------------------------------

def run_screening_for_owner(
    application_id: int,
    owner_email: str,
):
    """
    Screen an application only when its associated job
    belongs to the authenticated recruiter.
    """

    owner_email = jobs.normalize_owner_email(
        owner_email
    )

    # Get only jobs belonging to this recruiter.
    owned_jobs = jobs.list_jobs_for_owner(
        owner_email
    )

    authorized_job_ids = [
        item["id"]
        for item in owned_jobs
    ]

    # Retrieve application only through authorized job IDs.
    application = applications.get_application_for_jobs(
        application_id,
        authorized_job_ids,
    )

    if application is None:

        raise WorkflowError(
            "Application not found or you are not authorized "
            "to process this application."
        )

    # Retrieve the exact parent job with another ownership check.
    job = jobs.get_job_for_owner(
        application["job_id"],
        owner_email,
    )

    if job is None:

        raise WorkflowError(
            "The associated job is unavailable or unauthorized."
        )

    return _execute_screening(
        application_id,
        application,
        job,
    )
