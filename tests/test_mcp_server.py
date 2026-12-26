
import unittest
from unittest.mock import patch


class TestMCPServer(unittest.TestCase):

    def test_server_module_imports(self):
        """Check MCP server module imports."""

        import hireflow.mcp_server

        self.assertIsNotNone(hireflow.mcp_server)

    def test_list_hiring_jobs_tool_exists(self):
        import hireflow.mcp_server

        self.assertTrue(
            hasattr(hireflow.mcp_server, "list_hiring_jobs")
        )

    def test_get_job_details_tool_exists(self):
        import hireflow.mcp_server

        self.assertTrue(
            hasattr(hireflow.mcp_server, "get_job_details")
        )

    def test_application_status_tool_exists(self):
        import hireflow.mcp_server

        self.assertTrue(
            hasattr(
                hireflow.mcp_server,
                "get_application_status_summary"
            )
        )

    def test_server_instance_exists(self):
        import hireflow.mcp_server

        self.assertTrue(
            hasattr(hireflow.mcp_server, "mcp")
            or hasattr(hireflow.mcp_server, "server")
        )


if __name__ == "__main__":
    unittest.main()
