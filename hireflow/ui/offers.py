"""Recruiter-reviewed offer drafts and onboarding checklist."""
import streamlit as st

from hireflow.services.onboarding_drafts import prepare_offer_email, onboarding_checklist


def offers_page(owner_email):
    st.title('Offer & onboarding')
    st.caption('Enter approved terms yourself and review the draft with the appropriate company reviewer. The offer is not issued on this page.')
    st.info('Details stay in this app session while you prepare the preview. They are not sent to an AI model by this form.')
    with st.form('offer_details'):
        candidate = st.text_input('Candidate name', max_chars=100)
        role = st.text_input('Job title', max_chars=100)
        company = st.text_input('Company name', max_chars=100)
        start_date = st.text_input('Proposed start date', max_chars=100, placeholder='e.g. 1 September 2027')
        compensation = st.text_area('Approved compensation and benefits', max_chars=1200)
        terms = st.text_area('Approved employment terms and conditions', max_chars=2000)
        contact = st.text_input('Recruiter contact', max_chars=200)
        create = st.form_submit_button('Prepare offer preview')
    if create:
        st.session_state.pop('offer_preview', None)
        st.session_state.pop('offer_reviewed', None)
        try:
            st.session_state['offer_preview'] = prepare_offer_email(dict(candidate=candidate, role=role,
                company=company, start_date=start_date, compensation=compensation, terms=terms, contact=contact))
        except ValueError as error:
            st.warning(str(error))
    preview = st.session_state.get('offer_preview')
    if isinstance(preview, dict):
        st.subheader('Offer preview')
        st.caption('This preview is a snapshot. Submit the form again after changing the details.')
        st.write('Subject:', preview['subject'])
        st.text(preview['body'])
        reviewed = st.checkbox('I reviewed the offer terms with the appropriate company reviewer.', key='offer_reviewed')
        if st.button('Continue to recruiter email', disabled=not reviewed, key='offer_email_handoff'):
            st.session_state['gmail_handoff'] = dict(preview)
            st.session_state.pop('offer_preview', None)
            st.session_state['next_page'] = 'Recruiter email'
            st.rerun()
        st.caption('On the email page, enter the recipient, save the draft and approve sending separately. No email is sent from this page.')
    st.divider()
    st.subheader('Onboarding checklist')
    checklist = onboarding_checklist()
    st.text(checklist)
    st.download_button('Download checklist', checklist, file_name='onboarding-checklist.txt', mime='text/plain')
