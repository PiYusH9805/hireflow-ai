import unittest
from unittest.mock import AsyncMock, patch
from streamlit.testing.v1 import AppTest
from test_app import PROJECT_DIR, field
from hireflow.schemas.assistant import AssistantResponse


class MCPVoiceTests(unittest.TestCase):
    def test_reviewed_voice_submits_once_to_mcp_workflow(self):
        response = AssistantResponse(message='Found your jobs.', intent='list_jobs', success=True)
        with patch('hireflow.ui.mcp_assistant.read_settings', return_value={}), \
             patch('hireflow.ui.mcp_assistant.run_assistant_workflow', new_callable=AsyncMock, return_value=response) as workflow:
            app = AppTest.from_file(str(PROJECT_DIR / 'app.py'), default_timeout=30).run()
            app.sidebar.radio[0].set_value('MCP Assistant').run()
            app.session_state['voice_transcript'] = 'Show jobs'
            app.run()
            self.assertEqual(workflow.await_count, 0)
            field(app.text_area, 'Review and edit your message').set_value('Show all jobs').run()
            field(app.button, 'Send to assistant').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(workflow.await_args.kwargs['question'], 'Show all jobs')
            self.assertEqual(workflow.await_args.kwargs['owner_email'], 'test@example.com')
            app.run()
            self.assertEqual(workflow.await_count, 1)
            self.assertNotIn('Review and edit your message', [item.label for item in app.text_area])

    def test_long_transcript_is_not_submitted(self):
        with patch('hireflow.ui.mcp_assistant.read_settings', return_value={}), \
             patch('hireflow.ui.mcp_assistant.run_assistant_workflow', new_callable=AsyncMock) as workflow:
            app = AppTest.from_file(str(PROJECT_DIR / 'app.py'), default_timeout=30).run()
            app.sidebar.radio[0].set_value('MCP Assistant').run()
            app.session_state['voice_transcript'] = 'a' * 2001
            app.run()
            field(app.button, 'Send to assistant').click().run()
            self.assertEqual(workflow.await_count, 0)
            self.assertTrue(any('2,000' in e.value for e in app.error))
