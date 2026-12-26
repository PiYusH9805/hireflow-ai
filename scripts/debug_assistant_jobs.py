
"""
HireFlow AI - Assistant Jobs Diagnostic

Checks:
1. Project package location
2. Actual MCP response
3. Loaded formatter function
4. Final formatted job list
"""

import sys
import asyncio
import inspect

from pathlib import Path


# --------------------------------------------------
# 1. ADD PROJECT ROOT TO PYTHON PATH
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# --------------------------------------------------
# 2. IMPORT PROJECT MODULES
# --------------------------------------------------

from hireflow.services.mcp_client import list_hiring_jobs

from hireflow.workflows.assistant_workflow import (
    format_job_list,
)


# --------------------------------------------------
# 3. RUN DIAGNOSTIC
# --------------------------------------------------

async def main():

    print("\n========== PROJECT CHECK ==========\n")

    print("Project root:", ROOT)
    print("Python executable:", sys.executable)

    print("\n========== MCP DATA ==========\n")

    data = await list_hiring_jobs(
        include_archived=True
    )

    print("MCP DATA:")
    print(repr(data))

    print("\n========== LOADED FUNCTION ==========\n")

    print(
        "Function file:",
        inspect.getsourcefile(format_job_list)
    )

    print("\nLoaded function code:\n")

    print(inspect.getsource(format_job_list))

    print("\n========== FORMATTER RESULT ==========\n")

    formatted = format_job_list(data)

    print(formatted)

    print("\n========== COMPLETED ==========\n")


# --------------------------------------------------
# 4. ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    asyncio.run(main())
