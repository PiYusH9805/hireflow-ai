
"""
HireFlow AI - Local MCP Server

Initial version:
- Read-only job listing
- Job requirement lookup
- Application processing status summary

This server uses local stdio transport.
It deliberately does not expose resume contents, candidate PII,
database write operations, or calendar booking.
"""

import os
from collections import Counter
from typing import Any

from mcp.server import MCPServer

from hireflow.repositories.jobs import (
    init_database,
    get_job_for_owner,
    list_jobs_for_owner,
    normalize_owner_email,
)

from hireflow.repositories.applications import (
    init_applications,
    list_applications_for_jobs,
)


# --------------------------------------------------
# 1. MCP SERVER INITIALIZATION
# --------------------------------------------------

mcp = MCPServer(
    "HireFlow AI",
    instructions=(
        "You are connected to a local HireFlow AI recruitment "
        "workspace. Use available tools only for the operations "
        "they describe. Never infer candidate qualifications or "
        "make hiring decisions. This initial server provides "
        "read-only access to job information and aggregate "
        "application processing status."
    ),
)


def _authenticated_owner() -> str:
    """Read the recruiter identity injected by the authenticated host app."""

    value = os.environ.get("HIREFLOW_RECRUITER_EMAIL", "")
    return normalize_owner_email(value)


# --------------------------------------------------
# 2. DATABASE INITIALIZATION
# --------------------------------------------------

def ensure_job_schema():
    """Ensure the local jobs table exists."""

    init_database()


def ensure_application_schema():
    """Ensure the local jobs and applications tables exist."""

    init_database()
    init_applications()


# --------------------------------------------------
# 3. SAFE JOB SERIALIZATION
# --------------------------------------------------

def job_summary(job: dict) -> dict:
    """
    Return a limited job summary.

    Does not expose full descriptions or internal ownership fields.
    """

    return {
        "job_id": job["id"],
        "title": job["title"],
        "department": job["department"],
        "location": job["location"],
        "work_mode": job["work_mode"],
        "employment_type": job["employment_type"],
        "openings": job["openings"],
        "experience_years": job["experience"],
        "required_skills": job["required_skills"],
        "preferred_skills": job["preferred_skills"],
        "status": job["status"],
    }


def job_details(job: dict) -> dict:
    """Return job requirements and description."""

    return {
        **job_summary(job),
        "description": job["description"],
        "revision": job["revision"],
        "created_at": job["created_at"],
        "updated_at": job["updated_at"],
    }


def application_status_summary(
    job: dict,
    applications: list[dict],
) -> dict:
    """
    Return aggregate processing counts only.

    Candidate names, filenames, original resumes and extracted
    profiles are deliberately excluded.
    """

    counts = Counter(
        item["processing_status"]
        for item in applications
    )

    return {
        "job_id": job["id"],
        "job_title": job["title"],
        "total_applications": len(applications),
        "processing_status_counts": dict(counts),
    }


# --------------------------------------------------
# 4. MCP TOOL: LIST JOBS
# --------------------------------------------------

@mcp.tool()
def list_hiring_jobs(
    include_archived: bool = False,
) -> list[dict[str, Any]]:
    """
    List HireFlow jobs with basic job information.

    Set include_archived to true to include archived jobs.
    This tool does not expose candidate information.
    """

    ensure_job_schema()

    owner_email = _authenticated_owner()
    jobs = list_jobs_for_owner(owner_email)

    if not include_archived:
        jobs = [
            job
            for job in jobs
            if job["status"] != "Archived"
        ]

    return [
        job_summary(job)
        for job in jobs
    ]


# --------------------------------------------------
# 5. MCP TOOL: GET JOB DETAILS
# --------------------------------------------------

@mcp.tool()
def get_job_details(
    job_id: int,
) -> dict[str, Any]:
    """
    Retrieve the requirements and description for one job.

    Provide the integer job ID returned by list_hiring_jobs.
    """

    if job_id <= 0:
        return {
            "found": False,
            "message": "A valid positive job ID is required.",
        }

    ensure_job_schema()

    owner_email = _authenticated_owner()
    selected_job = get_job_for_owner(job_id, owner_email)

    if selected_job is None:
        return {
            "found": False,
            "job_id": job_id,
            "message": "Job not found.",
        }

    return {
        "found": True,
        "job": job_details(selected_job),
    }


# --------------------------------------------------
# 6. MCP TOOL: APPLICATION STATUS SUMMARY
# --------------------------------------------------

@mcp.tool()
def get_application_status_summary(
    job_id: int,
) -> dict[str, Any]:
    """
    Return application processing counts for a selected job.

    Does not return candidate names, filenames, resume text,
    extracted profiles, or individual application records.
    """

    if job_id <= 0:
        return {
            "found": False,
            "message": "A valid positive job ID is required.",
        }

    ensure_application_schema()

    owner_email = _authenticated_owner()
    selected_job = get_job_for_owner(job_id, owner_email)

    if selected_job is None:
        return {
            "found": False,
            "job_id": job_id,
            "message": "Job not found.",
        }

    applications = list_applications_for_jobs([job_id])

    return {
        "found": True,
        **application_status_summary(
            selected_job,
            applications,
        ),
    }


# --------------------------------------------------
# 7. MCP RESOURCE
# --------------------------------------------------

@mcp.resource("hireflow://capabilities")
def hireflow_capabilities() -> str:
    """Describe the capabilities of the local HireFlow MCP server."""

    return """
HireFlow AI MCP Server - Initial Version

Available tools:
1. list_hiring_jobs
2. get_job_details
3. get_application_status_summary

Access:
- Local stdio transport.
- Read-only recruitment information.
- No direct candidate resume access.
- No hiring or rejection actions.
- No interview calendar write operations.

The server is intended for controlled local development and testing.
"""


# --------------------------------------------------
# 8. SERVER ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
