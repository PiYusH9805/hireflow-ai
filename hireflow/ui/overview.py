import streamlit as st
from hireflow.repositories.applications import list_applications_for_jobs
from hireflow.repositories.monitoring import collect_due_alerts, list_alerts
from hireflow.repositories.jobs import get_job_for_owner
from hireflow.core.azure import safe_error


def monitoring_panel(owner_email):
    """Show local review snapshots; the button only runs one local pass."""
    st.subheader('Seven-day application reviews')
    st.caption('Counts are from HireFlow only. Job age starts when the local draft was created, not when a job was published. Automatic checks require a separately configured scheduler.')
    try:
        if st.button('Check for application reviews', key='check_application_reviews'):
            count = collect_due_alerts(owner_email)
            st.success(f'Check complete: {count} new local review alert(s). No notification was sent.')
        alerts = list_alerts(owner_email, limit=10)
    except Exception as error:
        st.error(safe_error(error))
        return
    if not alerts:
        st.info('No saved review alerts yet. Run a check after a draft reaches seven days.')
        return
    st.caption('Latest saved checks, up to 10. Counts are snapshots from the time checked.')
    for alert in alerts:
        with st.container(border=True):
            st.write(f"Job #{alert['job_id']} · {alert['title']}")
            st.write(f"{alert['application_count']} local application(s) at week {alert['cycle']}")
            st.caption(f"Checked: {alert['created_at']}")
            if st.button('Review job description', key=f"review_alert_{alert['job_id']}_{alert['cycle']}"):
                try:
                    job = get_job_for_owner(alert['job_id'], owner_email)
                    if not job or job['status'] != 'Draft':
                        st.warning('This draft is unavailable or archived. Open Manage jobs to review its status.')
                    else:
                        # Clear old filters so the intended job is visible on arrival.
                        st.session_state['jobs_filter_query'] = ''
                        st.session_state['jobs_filter_status'] = 'All'
                        st.session_state['focus_job'] = job['id']
                        st.session_state['next_page'] = 'Manage jobs'
                        st.rerun()
                except Exception as error:
                    st.error(safe_error(error))


def overview(jobs, owner_email=None):
    # The supplied jobs have already been scoped to the signed-in recruiter.
    applications = list_applications_for_jobs([job['id'] for job in jobs])
    st.markdown('''<div class="hf-hero"><div class="hf-kicker">HIREFLOW AI / HIRING OPERATIONS</div>
    <h1>Clear roles. Evidence-led reviews.</h1>
    <p>Turn hiring requirements into a job draft, understand each resume, and review the evidence behind every assessment.</p></div>''', unsafe_allow_html=True)
    cols = st.columns(4)
    cols[0].metric('Job drafts', sum(job['status'] == 'Draft' for job in jobs))
    cols[1].metric('Applications', len(applications))
    cols[2].metric('Evaluations ready', sum(app['processing_status'] == 'Ready for review' for app in applications))
    cols[3].metric('Processing issues', sum(app['processing_status'] == 'Failed' for app in applications))
    st.subheader('Your workflow')
    for col, number, title, description, target in zip(st.columns(3), ['01', '02', '03'],
            ['Define the role', 'Add applications', 'Review evidence'],
            ['Draft a JD with your assistant or edit it yourself.', 'Upload resumes and inspect the extracted source text.',
             'Run the agents, inspect citations and record your decision.'],
            ['Hiring Assistant', 'Applications', 'Applications']):
        with col:
            with st.container(border=True):
                st.caption(number)
                st.subheader(title)
                st.write(description)
                if st.button('Open ' + title.lower(), key=number, width='stretch'):
                    st.session_state['next_page'] = target
                    st.rerun()
    if owner_email:
        monitoring_panel(owner_email)
    st.subheader('Recent applications')
    if applications:
        # Plain Streamlit widgets keep this small list independent of pandas/NumPy.
        for item in applications[:10]:
            with st.container(border=True):
                role, status = st.columns([3, 1])
                role.write(f"#{item['id']} · {item['title']}")
                role.caption(item['filename'])
                status.write(item['processing_status'])
    else:
        st.info('No applications yet. Create a role, then upload your first resume.')


def architecture_page():
    st.title('System & models')
    st.write('Four AI agents plus a deterministic Scheduling Agent, with explicit human approvals.')
    from hireflow.core.azure import read_settings, safe_error
    try:
        settings = read_settings()
        for name, role in [('JD Agent', 'JD'), ('Resume Agent', 'PARSER'), ('Matching Agent', 'MATCHER'),
                           ('Interview Agent', 'INTERVIEW'), ('Evidence embeddings', 'EMBEDDING')]:
            label, deployment = st.columns([1, 2])
            label.write(name)
            deployment.code(settings[role], language=None)
    except Exception as error:
        st.info(safe_error(error))
    st.code('Upload → local extraction → Resume Agent → BM25 + vector retrieval → Matching Agent → citation checks → human review', language='text')
    st.write('The four agents may share one language-model deployment. Embeddings use a separate model. Human shortlisting unlocks interview question banks and invitation drafts.')
    st.write('PDF page / DOCX paragraph boundaries are preserved. Oversized text uses bounded overlapping chunks. Retrieval combines BM25, cosine similarity and reciprocal rank fusion. Matching also checks the full source text.')
    st.write('Scheduling Agent reads the connected Google organizer calendar, suggests timezone-aware slots and creates an event only after explicit approval. It uses deterministic time calculations, not an extra language-model deployment.')
    st.caption('Google OAuth setup is required. General email, external job publishing, OCR and procurement remain unconnected. Scheduling checks organizer availability only. Processing runs locally; results, approvals and booking history persist in SQLite.')
