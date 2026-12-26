"""Record, explicitly transcribe, review and send to the existing hiring chat."""

import streamlit as st

from hireflow.core.azure import safe_error
from hireflow.services.voice import transcribe_audio


def clear_voice():
    for key in ('voice_transcript', 'voice_error'):
        st.session_state.pop(key, None)
    st.session_state['voice_generation'] = st.session_state.get('voice_generation', 0) + 1


def voice_request(settings, disabled=False):
    with st.expander('🎙️ Speak your hiring requirement', expanded=False):
        st.caption('Record → convert to text → review → send. Hindi, English or Hinglish. '
                   'Your recording is sent to Azure only when you click Convert to text. '
                   'Replies appear as text; this is not a live voice call.')
        ready = bool(settings.get('TRANSCRIPTION'))
        if not ready:
            st.info('Voice needs an Azure speech-to-text deployment. Deploy gpt-4o-mini-transcribe '
                    'in the same Azure resource, then add its exact deployment name to .env.')
            st.code('AZURE_TRANSCRIPTION_DEPLOYMENT=gpt-4o-mini-transcribe', language='text')
        generation = st.session_state.get('voice_generation', 0)
        audio = st.audio_input('Record your message (up to 2 minutes)', sample_rate=16000,
                               key=f'voice_recording_{generation}', disabled=disabled or not ready)
        if st.button('Convert to text', disabled=disabled or not ready or audio is None):
            st.session_state.pop('voice_transcript', None)
            st.session_state.pop('voice_error', None)
            try:
                with st.spinner('Listening to your recording…'):
                    st.session_state['voice_transcript'] = transcribe_audio(audio.getvalue())
            except Exception as error:
                st.session_state['voice_error'] = safe_error(error)
        if st.session_state.get('voice_error'):
            st.error(st.session_state['voice_error'])
        if 'voice_transcript' in st.session_state:
            st.text_area('Review and edit your message', key='voice_transcript', max_chars=6000,
                         disabled=disabled)
            send, discard = st.columns(2)
            if send.button('Send to assistant', disabled=disabled or not st.session_state['voice_transcript'].strip()):
                request = st.session_state['voice_transcript'].strip()
                # Clear on the next rerun, before the transcript widget is created.
                st.session_state['voice_clear_pending'] = True
                return request
            if discard.button('Discard recording', disabled=disabled):
                st.session_state['voice_clear_pending'] = True
                st.rerun()
        st.caption('Allow microphone access in your browser. Open the app on localhost or HTTPS.')
    return None
