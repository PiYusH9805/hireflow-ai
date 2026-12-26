
"""
HireFlow AI - MCP Job Retrieval Diagnostic

Compares jobs stored directly in the database
with jobs returned through the MCP client.
"""

import sys
import asyncio

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from hireflow.repositories.jobs import (
    init_database,
    list_jobs,
)

from hireflow.services.mcp_client import (
    list_hiring_jobs,
)


async def main():

    print("\n========== DATABASE CHECK ==========\n")

    init_database()

    direct_jobs = list_jobs()

    print("Direct database job count:", len(direct_jobs))

    for job in direct_jobs:

        print({
            "id": job.get("id"),
            "title": job.get("title"),
            "status": job.get("status"),
        })

    print("\n========== MCP SERVER CHECK ==========\n")

    try:

        mcp_result = await list_hiring_jobs(
            include_archived=True
        )

        print("MCP result type:", type(mcp_result).__name__)

        print("MCP result:")

        print(repr(mcp_result))

    except Exception as error:

        print("MCP ERROR:", type(error).__name__)
        print("Message:", str(error))

    print("\n========== DIAGNOSTIC COMPLETED ==========\n")


if __name__ == "__main__":

    asyncio.run(main())
