
"""
HireFlow AI - MCP Client Service

This file connects Python application code to the
local HireFlow MCP server.

It provides simple functions to:
1. List jobs
2. Get job details
3. Get application status
"""

import os
import sys
import json

from pathlib import Path
from mcp import Client, StdioServerParameters

from hireflow.repositories.jobs import normalize_owner_email


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

MCP_SERVER_PATH = ROOT / "hireflow" / "mcp_server.py"


# Only allow these three read-only tools.
ALLOWED_TOOLS = {
    "list_hiring_jobs",
    "get_job_details",
    "get_application_status_summary",
}


# --------------------------------------------------
# 2. CREATE MCP SERVER CONFIGURATION
# --------------------------------------------------

def get_server_config(owner_email: str):
    """Prepare an MCP child process bound to the authenticated recruiter."""

    owner = normalize_owner_email(owner_email)
    # Stdio subprocesses need the basic process environment on Windows
    # (especially PATH and SYSTEMROOT) to launch Python and its DLLs.
    env = {
        key: os.environ[key]
        for key in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")
        if os.environ.get(key)
    }
    env.update({
        "PYTHONPATH": str(ROOT),
        "HIREFLOW_RECRUITER_EMAIL": owner,
    })

    # Preserve the custom database location, if configured.
    if os.getenv("HIREFLOW_DATA_DIR"):
        env["HIREFLOW_DATA_DIR"] = os.environ[
            "HIREFLOW_DATA_DIR"
        ]

    return StdioServerParameters(
        command=sys.executable,
        args=[str(MCP_SERVER_PATH)],
        env=env,
    )


# --------------------------------------------------
# 3. GENERIC MCP TOOL CALL
# --------------------------------------------------

async def call_hireflow_tool(tool_name, arguments, owner_email: str):
    """
    Connect to HireFlow MCP server and execute one tool.

    Only the three approved read-only tools are allowed.
    """

    if tool_name not in ALLOWED_TOOLS:
        raise ValueError(
            f"Tool is not allowed: {tool_name}"
        )

    if not MCP_SERVER_PATH.is_file():
        raise FileNotFoundError(
            f"MCP server not found: {MCP_SERVER_PATH}"
        )

    server = get_server_config(owner_email)

    try:
        async with Client(server) as client:

            # Discover tools available on the server.
            response = await client.list_tools()

            available_tools = {
                tool.name for tool in response.tools
            }

            if tool_name not in available_tools:
                raise RuntimeError(
                    f"MCP tool not found: {tool_name}"
                )

            # Execute the selected tool.
            result = await client.call_tool(
                tool_name,
                arguments,
                read_timeout_seconds=30,
            )

            if result.is_error:
                messages = [
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                ]

                raise RuntimeError(
                    "; ".join(messages) or "MCP tool failed."
                )

            # Return structured data when available.
            if result.structured_content is not None:
                return result.structured_content

            # Otherwise read normal text responses.
            messages = [
                item.text
                for item in result.content
                if hasattr(item, "text")
            ]

            if len(messages) == 1:
                try:
                    return json.loads(messages[0])
                except json.JSONDecodeError:
                    return messages[0]

            return messages

    except Exception as error:
        raise RuntimeError(
            f"Could not execute MCP tool "
            f"'{tool_name}': {error}"
        ) from error


# --------------------------------------------------
# 4. LIST JOBS
# --------------------------------------------------

async def list_hiring_jobs(include_archived=False, *, owner_email: str):
    """Get active or all jobs from HireFlow."""

    return await call_hireflow_tool(
        "list_hiring_jobs",
        {
            "include_archived": include_archived
        },
        owner_email,
    )


# --------------------------------------------------
# 5. GET JOB DETAILS
# --------------------------------------------------

async def get_job_details(job_id, *, owner_email: str):
    """Get details of one job."""

    if job_id <= 0:
        raise ValueError("Job ID must be positive.")

    return await call_hireflow_tool(
        "get_job_details",
        {
            "job_id": job_id
        },
        owner_email,
    )


# --------------------------------------------------
# 6. GET APPLICATION STATUS
# --------------------------------------------------

async def get_application_status(job_id, *, owner_email: str):
    """Get aggregate application status for a job."""

    if job_id <= 0:
        raise ValueError("Job ID must be positive.")

    return await call_hireflow_tool(
        "get_application_status_summary",
        {
            "job_id": job_id
        },
        owner_email,
    )
