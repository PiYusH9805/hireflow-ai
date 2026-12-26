
"""
HireFlow AI - MCP Client Integration Test

Connects to the local HireFlow MCP server using stdio.

Tests:
1. MCP connection
2. Tool discovery
3. Job listing tool execution
4. Resource discovery
"""

import sys
import json
import anyio

from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.types import TextContent


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

SERVER_SCRIPT = ROOT / "hireflow" / "mcp_server.py"

EXPECTED_TOOLS = {
    "list_hiring_jobs",
    "get_job_details",
    "get_application_status_summary",
}


# --------------------------------------------------
# 2. PRINT MCP RESPONSE
# --------------------------------------------------

def print_result(result):

    if result.is_error:
        print("\nMCP TOOL ERROR:")

        for block in result.content:
            if isinstance(block, TextContent):
                print(block.text)

        return False

    if result.structured_content is not None:

        print(
            json.dumps(
                result.structured_content,
                indent=2,
                ensure_ascii=False,
                default=str,
            )
        )

    else:

        for block in result.content:
            if isinstance(block, TextContent):
                print(block.text)

    return True


# --------------------------------------------------
# 3. CONNECT TO HIRE FLOW MCP SERVER
# --------------------------------------------------

async def main():

    if not SERVER_SCRIPT.is_file():
        raise FileNotFoundError(
            f"MCP server not found: {SERVER_SCRIPT}"
        )

    server = StdioServerParameters(
        command=sys.executable,
        args=[
            str(SERVER_SCRIPT),
        ],
        env={
            "PYTHONPATH": str(ROOT),
        },
    )

    print("=" * 55)
    print("HIREFLOW AI - MCP CLIENT TEST")
    print("=" * 55)

    print("\nStarting MCP server connection...")

    async with Client(server) as client:

        print("[PASS] MCP connection established")

        if client.server_info:
            print(
                "Server name:",
                client.server_info.name,
            )

        # ------------------------------------------
        # 4. DISCOVER AVAILABLE TOOLS
        # ------------------------------------------

        print("\nDiscovering MCP tools...")

        tool_result = await client.list_tools()

        available_tools = {
            tool.name for tool in tool_result.tools
        }

        for tool in tool_result.tools:

            print(f"\nTool: {tool.name}")
            print(f"Description: {tool.description}")

        missing = EXPECTED_TOOLS - available_tools

        if missing:
            raise RuntimeError(
                f"Required MCP tools missing: {sorted(missing)}"
            )

        print("\n[PASS] All three MCP tools discovered")

        # ------------------------------------------
        # 5. EXECUTE JOB LISTING TOOL
        # ------------------------------------------

        print("\nExecuting list_hiring_jobs...")

        result = await client.call_tool(
            "list_hiring_jobs",
            arguments={
                "include_archived": False,
            },
            read_timeout_seconds=30,
        )

        if not print_result(result):
            raise RuntimeError(
                "Job listing tool execution failed."
            )

        print("\n[PASS] Job listing tool executed")

        # ------------------------------------------
        # 6. DISCOVER MCP RESOURCES
        # ------------------------------------------

        print("\nDiscovering MCP resources...")

        resources = await client.list_resources()

        for resource in resources.resources:
            print(f"Resource: {resource.uri}")

        print("\n[PASS] Resource discovery completed")

    print("\n" + "=" * 55)
    print("HIREFLOW AI MCP TEST COMPLETED")
    print("=" * 55)


# --------------------------------------------------
# 7. APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    try:
        anyio.run(main)

    except Exception as error:

        print("\nMCP CLIENT TEST FAILED")
        print(f"Reason: {type(error).__name__}: {error}")

        raise SystemExit(1)
