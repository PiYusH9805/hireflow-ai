"""Short microphone recordings to text. Audio stays in memory and is not logged."""

from io import BytesIO
import wave

from openai import AzureOpenAI

from hireflow.core.azure import AzureSetupError, read_settings


def transcribe_audio(audio: bytes) -> str:
    if not audio or len(audio) > 10 * 1024 * 1024:
        raise AzureSetupError('Record a short voice message (maximum 10 MB / 2 minutes).')
    try:
        with wave.open(BytesIO(audio), 'rb') as recording:
            duration = recording.getnframes() / recording.getframerate()
            if not 0 < duration <= 120:
                raise AzureSetupError('Please record between 1 second and 2 minutes.')
    except (wave.Error, EOFError, ZeroDivisionError) as error:
        raise AzureSetupError('This recording could not be read. Record again using the microphone.') from error
    settings = read_settings()
    if not settings.get('TRANSCRIPTION'):
        raise AzureSetupError('Set AZURE_TRANSCRIPTION_DEPLOYMENT in .env to your deployed speech-to-text model name.')
    with AzureOpenAI(api_key=settings['AZURE_OPENAI_API_KEY'],
                     azure_endpoint=settings['base_url'].removesuffix('/openai/v1/'),
                     api_version='2025-04-01-preview', timeout=60.0, max_retries=0) as client:
        result = client.audio.transcriptions.create(
            model=settings['TRANSCRIPTION'], file=('voice.wav', audio, 'audio/wav'),
            response_format='json',
            prompt='Hiring requirements in Hindi, English or Hinglish. Preserve technical terms and the spoken language.',
        )
    text = result.text.strip()
    if not text:
        raise AzureSetupError('No speech was detected. Please record again or type your request.')
    if len(text) > 6000:
        raise AzureSetupError('The transcript is too long. Please record a shorter request.')
    return text
