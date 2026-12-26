import unittest
from io import BytesIO
from unittest.mock import MagicMock, patch
import wave

from streamlit.testing.v1 import AppTest
from hireflow.core.azure import AzureSetupError
from hireflow.services.voice import transcribe_audio
from test_azure_agent import example_reply
from test_app import PROJECT_DIR, field


def recording(seconds=1):
    data = BytesIO()
    with wave.open(data, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b'\x00\x00' * 16000 * seconds)
    return data.getvalue()


class VoiceTests(unittest.TestCase):
    def test_bad_recording_and_missing_deployment_do_not_call_azure(self):
        with patch('hireflow.services.voice.AzureOpenAI') as client, \
                patch('hireflow.services.voice.read_settings', return_value={}):
            for data in (b'', b'not wav', recording(121), recording()):
                with self.assertRaises(AzureSetupError):
                    transcribe_audio(data)
            client.assert_not_called()

    def test_deployment_routing_and_empty_transcript(self):
        settings = dict(TRANSCRIPTION='my-speech', AZURE_OPENAI_API_KEY='fake',
                        base_url='https://example.openai.azure.com/openai/v1/')
        with patch('hireflow.services.voice.read_settings', return_value=settings), \
                patch('hireflow.services.voice.AzureOpenAI') as constructor:
            client = constructor.return_value.__enter__.return_value
            client.audio.transcriptions.create.return_value.text = ' Python developer chahiye '
            self.assertEqual(transcribe_audio(recording()), 'Python developer chahiye')
            self.assertEqual(client.audio.transcriptions.create.call_args.kwargs['model'], 'my-speech')
            client.audio.transcriptions.create.return_value.text = ' '
            with self.assertRaises(AzureSetupError):
                transcribe_audio(recording())

    def test_reviewed_voice_uses_chat_once_and_clears_transcript(self):
        with patch('hireflow.ui.assistant.read_settings', return_value={}), \
                patch('hireflow.ui.assistant.ask_agent', return_value=example_reply()) as agent:
            app = AppTest.from_file(str(PROJECT_DIR / 'app.py'), default_timeout=30).run()
            app.sidebar.radio[0].set_value('Hiring Assistant').run()
            app.session_state['voice_transcript'] = 'Python developer chahiye'
            app.run()
            self.assertEqual(agent.call_count, 0)
            field(app.text_area, 'Review and edit your message').set_value('Senior Python developer chahiye').run()
            field(app.button, 'Send to assistant').click().run()
            self.assertEqual(len(app.exception), 0)
            self.assertEqual(agent.call_args.args[1], 'Senior Python developer chahiye')
            app.run()
            self.assertEqual(agent.call_count, 1)
            self.assertNotIn('Review and edit your message', [item.label for item in app.text_area])
