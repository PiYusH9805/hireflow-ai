
import unittest
from unittest.mock import AsyncMock, patch


class TestMCPClient(unittest.IsolatedAsyncioTestCase):

    @patch(
        "hireflow.services.mcp_client.call_hireflow_tool",
        new_callable=AsyncMock
    )
    async def test_list_hiring_jobs(self, mock_call):

        from hireflow.services.mcp_client import list_hiring_jobs

        mock_call.return_value = [
            {"job_id": 1, "title": "Python Developer"}
        ]

        result = await list_hiring_jobs(owner_email="recruiter@example.com")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["job_id"], 1)
        mock_call.assert_awaited_once()

    @patch(
        "hireflow.services.mcp_client.call_hireflow_tool",
        new_callable=AsyncMock
    )
    async def test_get_job_details(self, mock_call):

        from hireflow.services.mcp_client import get_job_details

        mock_call.return_value = {
            "job_id": 1,
            "title": "Python Developer"
        }

        result = await get_job_details(1, owner_email="recruiter@example.com")

        self.assertEqual(result["job_id"], 1)
        mock_call.assert_awaited_once()

    @patch(
        "hireflow.services.mcp_client.call_hireflow_tool",
        new_callable=AsyncMock
    )
    async def test_get_application_status(self, mock_call):

        from hireflow.services.mcp_client import get_application_status

        mock_call.return_value = {
            "total_applications": 5
        }

        result = await get_application_status(1, owner_email="recruiter@example.com")

        self.assertEqual(result["total_applications"], 5)
        mock_call.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
