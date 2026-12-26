
"""
HireFlow AI - MCP Tools for LangGraph

This file converts MCP client functions into
tools that LangGraph can use.

Available tools:
1. List hiring jobs
2. Get job details
3. Get application status
"""

import json

from langchain_core.tools import tool

from hireflow.services.mcp_client import (
    list_hiring_jobs as mcp_list_jobs,
    get_job_details as mcp_get_job,
    get_application_status as mcp_get_application_status,
)


# --------------------------------------------------
# 1. FORMAT TOOL RESPONSE
# --------------------------------------------------

def format_result(data):
    """Convert MCP response into readable JSON text."""

    return json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
        default=str,
    )


# --------------------------------------------------
# 2. CREATE OWNER-BOUND TOOLS
# --------------------------------------------------

def get_hireflow_tools(owner_email: str):
    """Return read-only tools whose owner is fixed by trusted app context.

    The recruiter identity is captured in closures. It is deliberately not
    included in the tool schemas, so the model cannot choose another owner.
    """

    from hireflow.repositories.jobs import normalize_owner_email

    owner = normalize_owner_email(owner_email)

    @tool("hireflow_list_jobs")
    async def hireflow_list_jobs(include_archived: bool = False) -> str:
        """List jobs belonging to the authenticated recruiter."""
        result = await mcp_list_jobs(
            include_archived=include_archived, owner_email=owner
        )
        return format_result(result)

    @tool("hireflow_get_job_details")
    async def hireflow_get_job_details(job_id: int) -> str:
        """Get requirements and description for one owned job."""
        result = await mcp_get_job(job_id=job_id, owner_email=owner)
        return format_result(result)

    @tool("hireflow_get_application_status")
    async def hireflow_get_application_status(job_id: int) -> str:
        """Get aggregate processing status for one owned job."""
        result = await mcp_get_application_status(
            job_id=job_id, owner_email=owner
        )
        return format_result(result)

    return [
        hireflow_list_jobs,
        hireflow_get_job_details,
        hireflow_get_application_status,
    ]
