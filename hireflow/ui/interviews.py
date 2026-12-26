import streamlit as st
import json
from hireflow.repositories import applications, interviews
from hireflow.workflows.interview import create_interview
from hireflow.core.azure import safe_error
from hireflow.repositories.jobs import connection, list_jobs_for_owner


def interviews_page(owner_email=None):
    st.title('Interview preparation')
    st.write('Prepare questions and an invitation for candidates you have shortlisted.')
    st.caption('This page prepares questions and drafts only. After approving preparation, open Scheduling to find Google Calendar slots and explicitly approve an invitation.')
    if owner_email:
        owned_jobs = list_jobs_for_owner(owner_email)
        owned_job_ids = [job['id'] for job in owned_jobs]
        apps = applications.list_applications_for_jobs(owned_job_ids)
    else:
        # Used only by isolated legacy UI tests.
        apps = applications.list_applications()
    if not apps:
        st.info('Upload, evaluate and shortlist a candidate in Applications first.')
        return
    labels={a['id']:f"#{a['id']} · {a['filename']} · {a['title']}" for a in apps}
    requested_id = st.session_state.pop('handoff_application_id', None)
    if requested_id is not None and requested_id not in labels:
        st.warning('The requested application was not found in your workspace. Select an application from the list.')
    options = list(labels)
    if requested_id in labels:
        st.session_state['interview_application_selection'] = requested_id
    elif st.session_state.get('interview_application_selection') not in labels:
        st.session_state['interview_application_selection'] = options[0]
    app_id=st.selectbox('Application',options,format_func=labels.get,key='interview_application_selection')
    evaluations=applications.list_evaluations(app_id)
    if not evaluations:
        st.info('Run parsing & matching and save a human shortlist decision first.')
        return
    evaluation=evaluations[0]
    try:
        if owner_email:
            interviews.eligible_review_for_owner(evaluation['id'], owner_email)
        else:
            interviews.eligible_review(evaluation['id'])
        eligible=True
    except Exception as error:
        eligible=False
        st.info(safe_error(error))
    with st.form(f'interview_{app_id}'):
        duration=st.selectbox('Interview duration (minutes)',[30,45,60,90],index=1)
        slot=st.text_input('Proposed date/time and timezone',placeholder='20 October 2026, 3:00 PM IST (Asia/Kolkata)',max_chars=300)
        meeting=st.text_area('Meeting link or location',max_chars=1000)
        consent=st.checkbox('Generate questions using this resume and job in Azure.')
        generate=st.form_submit_button('Generate interview draft',disabled=not eligible)
    if generate:
        if not consent:
            st.warning('Confirm Azure processing before generating questions.')
        else:
            try:
                with st.spinner('Preparing interview questions…'):
                    create_interview(app_id,duration,slot,meeting,owner_email=owner_email)
                st.success('Draft saved. Review the questions and invitation below.')
            except Exception as error:
                st.error(safe_error(error))
    drafts = (
        interviews.list_plans_for_owner(evaluation['id'], owner_email)
        if owner_email else interviews.list_plans(evaluation['id'])
    )
    for draft in drafts:
        with st.expander(f"Draft #{draft['id']} · {draft['created_at']}",expanded=True):
            try:
                with connection() as db:
                    if owner_email:
                        interviews.check_eligible_for_owner(
                            db, evaluation['id'], draft['review_id'], owner_email
                        )
                    else:
                        interviews.check_eligible(db,evaluation['id'],draft['review_id'])
                current=True
            except Exception:
                current=False
                st.warning('This draft is outdated. Generate a new draft after reviewing the latest evaluation.')
            st.caption(f"{draft['logistics_json']['duration']} minutes, including 10 minutes reserved for introductions and candidate questions.")
            for i,q in enumerate(draft['plan_json']['questions'],1):
                st.write(f"{i}. {q['question']}")
                st.caption(f"{q['criterion_id']} · {q['minutes']} minutes")
                st.write('Listen for: '+ '; '.join(q['listen_for']))
                for evidence in q['evidence']:
                    st.caption('Resume source: '+evidence['source_id'])
                    st.text(evidence['quote'])
            for note in draft['plan_json']['interviewer_notes']:
                st.write(note)
            st.subheader('Invitation draft')
            st.text(draft['invitation'])
            reviewed=st.checkbox('I reviewed the questions, proposed time and invitation.',key=f"approve_interview_{draft['id']}")
            if st.button('Approve preparation draft',key=f"approve_plan_{draft['id']}",disabled=not reviewed or not current or bool(draft['approved_at'])):
                try:
                    if owner_email:
                        interviews.approve_plan_for_owner(draft['id'], owner_email)
                    else:
                        interviews.approve_plan(draft['id'])
                    st.rerun()
                except Exception as error:
                    st.error(safe_error(error))
            if draft['approved_at'] and current:
                st.success('Preparation approved. No email sent or event booked.')
                if st.button('Continue to scheduling', key=f"schedule_plan_{draft['id']}"):
                    st.session_state['handoff_application_id'] = app_id
                    st.session_state['handoff_plan_id'] = draft['id']
                    st.session_state['next_page'] = 'Scheduling'
                    st.rerun()
                st.download_button('Download invitation text',draft['invitation'],file_name=f"invitation-{draft['id']}.txt",key=f"download_invitation_{draft['id']}")
                st.download_button('Download question bank',json.dumps(draft['plan_json'],ensure_ascii=False,indent=2),
                    file_name=f"questions-{draft['id']}.json",mime='application/json',key=f"download_questions_{draft['id']}")
