"""Review an immutable email draft before explicit Gmail sending."""
import streamlit as st
from hireflow.services.gmail_delivery import create_draft, get_draft, gmail_account, send_draft, list_outbox
from hireflow.core.azure import safe_error


def gmail_page(owner_email):
    st.title('Recruiter email')
    st.caption('Compose and review one email at a time. Nothing is sent until you explicitly approve the saved draft.')
    account = gmail_account()
    if account != owner_email:
        st.info('Connect the signed-in recruiter’s Gmail account. See docs/GMAIL_SETUP.md.')
    else:
        st.success(f'Connected Gmail: {account}')
    handoff = st.session_state.pop('gmail_handoff', None)
    if isinstance(handoff, dict) and isinstance(handoff.get('subject'), str) and isinstance(handoff.get('body'), str):
        st.session_state['gmail_compose_subject'] = handoff['subject']
        st.session_state['gmail_compose_body'] = handoff['body']
        st.session_state['gmail_compose_recipient'] = ''
        st.info('Assistant draft loaded. Add the recipient and replace placeholders before saving.')
    with st.form('gmail_compose', clear_on_submit=False):
        recipient = st.text_input('Recipient email', key='gmail_compose_recipient')
        subject = st.text_input('Subject', max_chars=200, key='gmail_compose_subject')
        body = st.text_area('Message', height=240, max_chars=15000, key='gmail_compose_body')
        saved = st.form_submit_button('Save draft for review')
    if saved:
        try:
            st.session_state['gmail_pending_id'] = create_draft(owner_email, recipient, subject, body)
            st.rerun()
        except Exception as error:
            st.error(safe_error(error))
    rows = list_outbox(owner_email)
    if rows:
        labels = {row['id']: f"{row['subject']} · {row['recipient']} · {row['status']}" for row in rows}
        current = st.session_state.get('gmail_pending_id')
        options = list(labels)
        index = options.index(current) if current in labels else 0
        key = st.selectbox('Saved email', options, index=index, format_func=labels.get)
    else:
        key = None
    if not key:
        return
    try:
        draft = get_draft(key, owner_email)
    except Exception as error:
        st.error(safe_error(error))
        return
    with st.container(border=True):
        st.subheader('Review saved draft')
        st.write('To:', draft['recipient'])
        st.write('Subject:', draft['subject'])
        st.text(draft['body'])
        st.caption(f"Status: {draft['status']}")
        if draft['status'] == 'Draft':
            approved = st.checkbox('I reviewed the recipient, subject and message and approve sending.', key=f'gmail_approve_{key}')
            if st.button('Approve and send', type='primary', disabled=not approved or account != owner_email, key=f'gmail_send_{key}'):
                try:
                    send_draft(key, owner_email, approved=True)
                    st.rerun()
                except Exception as error:
                    st.error(safe_error(error))
        elif draft['status'] == 'Sent':
            st.success('Gmail accepted the message. Recipient delivery is not confirmed.')
        else:
            st.warning('A send was attempted but its outcome is unresolved. Check Gmail Sent before creating another email.')
