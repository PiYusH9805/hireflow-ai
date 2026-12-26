
"""
HireFlow AI - MCP LangGraph Tools Tests

Tests the connection between:
LangGraph Tools -> MCP Client Functions

No Azure API calls or real MCP server connection required.
"""

import json
import unittest

from unittest.mock import AsyncMock, patch

from hireflow.services.mcp_langgraph_tools import get_hireflow_tools

OWNER = "recruiter@example.com"


class MCPToolsTests(unittest.IsolatedAsyncioTestCase):

    # --------------------------------------------------
    # TEST 1: CHECK AVAILABLE TOOLS
    # --------------------------------------------------

    def test_all_three_tools_are_registered(self):

        tools = get_hireflow_tools(OWNER)

        tool_names = {
            tool.name for tool in tools
        }

        expected = {
            "hireflow_list_jobs",
            "hireflow_get_job_details",
            "hireflow_get_application_status",
        }

        self.assertEqual(tool_names, expected)

    # --------------------------------------------------
    # TEST 2: LIST JOBS
    # --------------------------------------------------

    async def test_list_jobs_calls_mcp_client(self):

        fake_jobs = [
            {
                "job_id": 1,
                "title": "Python Developer",
                "status": "Draft",
            }
        ]

        with patch(
            "hireflow.services.mcp_langgraph_tools.mcp_list_jobs",
            new_callable=AsyncMock,
        ) as mock_function:

            mock_function.return_value = fake_jobs

            tool = get_hireflow_tools(OWNER)[0]
            result = await tool.ainvoke({"include_archived": False})

        mock_function.assert_awaited_once_with(
            include_archived=False, owner_email=OWNER
        )

        self.assertEqual(
            json.loads(result),
            fake_jobs,
        )

    # --------------------------------------------------
    # TEST 3: GET JOB DETAILS
    # --------------------------------------------------

    async def test_get_job_details_calls_mcp_client(self):

        fake_job = {
            "found": True,
            "job": {
                "job_id": 1,
                "title": "Python Developer",
            },
        }

        with patch(
            "hireflow.services.mcp_langgraph_tools.mcp_get_job",
            new_callable=AsyncMock,
        ) as mock_function:

            mock_function.return_value = fake_job

            tool = get_hireflow_tools(OWNER)[1]
            result = await tool.ainvoke({"job_id": 1})

        mock_function.assert_awaited_once_with(
            job_id=1, owner_email=OWNER
        )

        self.assertEqual(
            json.loads(result),
            fake_job,
        )

    # --------------------------------------------------
    # TEST 4: APPLICATION STATUS
    # --------------------------------------------------

    async def test_application_status_calls_mcp_client(self):

        fake_status = {
            "found": True,
            "job_id": 1,
            "total_applications": 5,
        }

        with patch(
            "hireflow.services.mcp_langgraph_tools.mcp_get_application_status",
            new_callable=AsyncMock,
        ) as mock_function:

            mock_function.return_value = fake_status

            tool = get_hireflow_tools(OWNER)[2]
            result = await tool.ainvoke({"job_id": 1})

        mock_function.assert_awaited_once_with(
            job_id=1, owner_email=OWNER
        )

        self.assertEqual(
            json.loads(result),
            fake_status,
        )

    # --------------------------------------------------
    # TEST 5: ONLY APPROVED TOOLS ARE EXPOSED
    # --------------------------------------------------

    def test_no_write_tools_are_exposed(self):

        tools = get_hireflow_tools(OWNER)

        tool_names = {
            tool.name for tool in tools
        }

        for name in tool_names:

            self.assertIn(
                name,
                {
                    "hireflow_list_jobs",
                    "hireflow_get_job_details",
                    "hireflow_get_application_status",
                },
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
