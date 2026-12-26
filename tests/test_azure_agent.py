"""Offline tests; fake credentials and mocked model responses, no Azure billing."""

import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from hireflow.core import azure as azure_client
from hireflow.agents import jd_agent as hiring_agent
from hireflow.agents.jd_agent import AgentReply, JobDraft
import test_app
from test_app import PROJECT_DIR, sample_job, field


def example_reply():
    values = sample_job()
    values["required_skills"] = ["Python", "SQL"]
    values["preferred_skills"] = ["Azure"]
    return AgentReply(message="Review your proposed JD.", draft=JobDraft(**values))


class ConfigurationTests(unittest.TestCase):
    def test_settings_load_without_printing_secrets_and_normalize_endpoint(self):
        values = dict(AZURE_OPENAI_API_KEY="fake-test-only-key",
                      AZURE_OPENAI_ENDPOINT="https://example.openai.azure.com/openai/v1/",
                      AZURE_OPENAI_DEPLOYMENT="my-mini-deployment")
        with patch.dict(os.environ, {}, clear=True), patch("hireflow.core.azure.dotenv_values", return_value=values):
            settings = azure_client.read_settings()
        self.assertEqual(settings["base_url"], "https://example.openai.azure.com/openai/v1/")
        self.assertEqual(settings["AZURE_OPENAI_DEPLOYMENT"], "my-mini-deployment")

    def test_missing_settings_and_non_azure_endpoint_rejected(self):
        with patch.dict(os.environ, {}, clear=True), patch("hireflow.core.azure.dotenv_values", return_value={}):
            with self.assertRaises(azure_client.AzureSetupError):
                azure_client.read_settings()
        values = dict(AZURE_OPENAI_API_KEY="fake-test-only-key",
                      AZURE_OPENAI_ENDPOINT="https://example.org/",
                      AZURE_OPENAI_DEPLOYMENT="my-mini-deployment")
        with patch.dict(os.environ, {}, clear=True), patch("hireflow.core.azure.dotenv_values", return_value=values):
            with self.assertRaises(azure_client.AzureSetupError):
                azure_client.read_settings()
        self.assertNotIn("secret-key", azure_client.safe_error(RuntimeError("secret-key")))

    def test_agent_uses_deployment_schema_and_handles_refusal(self):
        fake_client = MagicMock()
        message = SimpleNamespace(refusal=None, parsed=example_reply())
        fake_client.chat.completions.parse.return_value = SimpleNamespace(choices=[SimpleNamespace(message=message)])
        manager = MagicMock()
        manager.__enter__.return_value = fake_client
        with patch("hireflow.agents.jd_agent.read_settings", return_value={"JD": "deployment-not-model"}), \
                patch("hireflow.agents.jd_agent.make_client", return_value=manager):
            result = hiring_agent.ask_agent([], "Create the agreed role")
            self.assertEqual(result.draft.title, "Data Scientist")
            arguments = fake_client.chat.completions.parse.call_args.kwargs
            self.assertEqual(arguments["model"], "deployment-not-model")
            self.assertIs(arguments["response_format"], AgentReply)
            self.assertFalse(arguments["store"])
            message.refusal = "Cannot help"
            with self.assertRaises(ValueError):
                hiring_agent.ask_agent([], "Retry")

    def test_invalid_model_draft_rejected_before_save(self):
        reply = example_reply()
        reply.draft.openings = -1
        with self.assertRaises(ValueError):
            hiring_agent.draft_values(reply.draft)


class AssistantUITests(unittest.TestCase):
    setUp = test_app.HireFlowTests.setUp

    def test_preview_requires_approval_and_rerun_does_not_duplicate_save(self):
        from hireflow.repositories import jobs as database
        with patch("hireflow.ui.assistant.read_settings", return_value={}), \
                patch("hireflow.ui.assistant.ask_agent", return_value=example_reply()) as agent:
            app = AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=20).run()
            app.sidebar.radio[0].set_value("Hiring Assistant").run()
            app.chat_input[0].set_value("Create a Data Scientist JD with the agreed requirements").run()
            self.assertEqual(len(app.exception), 0)
            self.assertEqual(database.list_jobs(), [])
            self.assertEqual(agent.call_count, 1)
            field(app.button, "Approve & save draft").click().run()
            self.assertEqual(len(database.list_jobs()), 1)
            app.run()
            self.assertEqual(len(database.list_jobs()), 1)
            self.assertTrue(field(app.button, "Approve & save draft").disabled)
            self.assertEqual(agent.call_count, 1)

    def test_failed_revision_invalidates_previous_preview(self):
        from hireflow.repositories import jobs as database
        with patch("hireflow.ui.assistant.read_settings", return_value={}), \
                patch("hireflow.ui.assistant.ask_agent", side_effect=[example_reply(), RuntimeError("private-debug-message")]):
            app = AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=20).run()
            app.sidebar.radio[0].set_value("Hiring Assistant").run()
            app.chat_input[0].set_value("Prepare the draft").run()
            app.chat_input[0].set_value("Change required skills to Django").run()
            self.assertEqual(len(app.exception), 0)
            self.assertNotIn("Approve & save draft", [button.label for button in app.button])
            self.assertEqual(database.list_jobs(), [])
            self.assertNotIn("private-debug-message", " ".join(error.value for error in app.error))


if __name__ == "__main__":
    unittest.main()
