"""Resume intake, source inspection, evidence review and human decisions."""
import streamlit as st
from hireflow.repositories import applications as repo
from hireflow.services.documents import extract_resume
from hireflow.workflows.screening import (
    run_screening,
    run_screening_for_owner,
)
from hireflow.schemas.resumes import WorkflowError
from hireflow.core.azure import safe_error


def applications_page(
    jobs: list[dict],
    owner_email: str | None = None,
):
    st.title('Applications')

    # Jobs passed by app.py are already owner-scoped
    # in normal application execution.
    job_by_id = {
        job["id"]: job
        for job in jobs
    }

    authorized_job_ids = list(job_by_id)

    # Retrieve applications only for visible jobs.
    items = repo.list_applications_for_jobs(
        authorized_job_ids
    )
    st.write('Attach a resume to a role, inspect its source text, then run evidence-based screening.')
    available = {job['id']: job for job in jobs if job['status'] == 'Draft'}
    with st.expander(
    'Add a resume',
    expanded=not items,
        ):
        if not available:
            st.info('Create or restore a job draft first.')
        else:
            with st.form('upload_resume', clear_on_submit=True):
                job_id = st.selectbox('Role for this application', list(available),
                                      format_func=lambda key: f"#{key} · {available[key]['title']}")
                upload = st.file_uploader('Resume (PDF or DOCX)', type=['pdf', 'docx'], max_upload_size=5)
                st.caption('Text-based documents only, up to 5 MB and 20 PDF pages. Uploading extracts text locally; AI processing is a separate action.')
                submit = st.form_submit_button('Upload & extract', type='primary')
            if submit:
                if upload is None:
                    st.error('Choose a resume file first.')
                else:
                    try:
                        content = upload.getvalue()
                        extraction = extract_resume(upload.name, content)


                        if owner_email:
                            identifier, created = repo.add_application_for_owner(
                                job_id=job_id,
                                content=content,
                                extraction=extraction,
                                owner_email=owner_email,
                            )
                        else:
                            # Legacy test/local compatibility only. The normal
                            # app always supplies the verified recruiter email.
                            identifier, created = repo.add_application(
                                job_id, content, extraction
                            )
                        
                        
                        st.success(f"Application #{identifier} {'created' if created else 'already exists for this resume and job'}.")
                    except WorkflowError as error:
                        st.error(str(error))

    if not items:
        st.info('Your applications will appear here after the first resume upload.')
        return
    labels = {item['id']: f"#{item['id']} · {item['filename']} · {item['title']}" for item in items}
    app_id = st.selectbox('Choose an application', list(labels), format_func=labels.get)
    application = repo.get_application_for_jobs(
        app_id,
        authorized_job_ids,
    )

    if application is None:
        st.error(
            "This application is unavailable or does not belong "
            "to a job you are authorized to access."
        )
        return

    job = job_by_id.get(application["job_id"])

    if job is None:
        st.error(
            "The associated job is not available in your workspace."
        )
        return
    status_message = st.empty()
    status_message.caption(f"Processing: {application['processing_status']} · Job #{job['id']} · {application['created_at'][:10]} UTC")
    source, results = st.tabs(['Resume & source text', 'Evaluation & review'])
    with source:
        st.download_button('Download original resume', data=bytes(application['original']),
                           file_name=application['filename'], key=f'download_{app_id}')
        for warning in application['extraction']['warnings']:
            st.warning(warning)
        for block in application['extraction']['blocks']:
            with st.expander(f"{block['label']} · {block['id']}"):
                st.text(block['text'])
    with results:
        st.caption('Assessment criteria: required skills, preferred skills and minimum experience from the job form. Put mandatory skills into those fields before screening.')
        st.caption('Processing sends this resume and relevant job criteria to your configured Azure models. It does not send emails or make a hiring decision.')
        error_message = st.empty()
        if application['error']:
            error_message.error(application['error'])
        confirmed = st.checkbox('I have checked the extracted text and am authorized to process this resume with Azure.', key=f'consent_{app_id}')
        if st.button('Run parsing & matching', type='primary', disabled=not confirmed or job['status'] == 'Archived'):
            error_message.empty()
            status_message.caption(f"Processing: Running · Job #{job['id']}")
            try:
                with st.spinner('Parsing resume → retrieving evidence → assessing job criteria…'):
                    if owner_email:
                        run_screening_for_owner(app_id, owner_email)
                    else:
                        # Legacy test/local compatibility only.
                        run_screening(app_id)
                st.rerun()
            except Exception as error:
                status_message.caption(f"Processing: Failed · Job #{job['id']}")
                error_message.error(safe_error(error))
        evaluations = repo.list_evaluations(app_id)
        if not evaluations:
            st.info('No evaluation yet. Run screening after checking the source text.')
            return
        by_id = {item['id']: item for item in evaluations}
        eval_id = st.selectbox('Evaluation version', list(by_id),
                               format_func=lambda key: f"#{key} · {by_id[key]['created_at']} · job revision {by_id[key]['job_revision']}")
        evaluation = by_id[eval_id]
        stale = evaluation['job_revision'] != job['revision']
        if stale:
            st.warning('Job requirements changed after this evaluation. Run screening again before recording a decision.')
        result = evaluation['result_json']
        labels = {item['id']: item['label'] for item in result['criteria']}
        supported = sum(item['status'] == 'supported' for item in result['assessments'])
        st.subheader(f"{supported} of {len(result['criteria'])} criteria supported by documented evidence")
        st.caption('This count includes preferred criteria. It is not a hiring score or probability of success.')
        for assessment in result['assessments']:
            with st.container(border=True):
                st.text(f"{labels[assessment['criterion_id']]} — {assessment['status'].upper()}")
                st.text(assessment['explanation'])
                for evidence in assessment['evidence']:
                    st.caption(f"Source: {evidence['source_id']}")
                    st.text(evidence['quote'])
        for limitation in result['limitations'] + evaluation['profile_json']['uncertainties']:
            st.text('Review note: ' + limitation)
        with st.expander('Structured profile and execution details'):
            st.json(evaluation['profile_json'])
            st.json(evaluation['metadata_json'])
        st.subheader('Your review')
        with st.form(f'review_{eval_id}'):
            decision = st.selectbox('Recruiter decision', ['Needs clarification', 'Shortlist for interview', 'Not proceeding'])
            notes = st.text_area('Review notes', max_chars=4000,
                                 help='Record extraction errors, evidence disagreements or your decision rationale.')
            approved = st.checkbox('I reviewed the original resume and the evidence for this decision.')
            save = st.form_submit_button('Save human review', disabled=stale or job['status'] == 'Archived')
        if save:
            if not approved:
                st.error('Confirm that you reviewed the evidence before saving a decision.')
            else:
                try:
                    repo.add_review(eval_id, decision, notes, job['revision'])
                    st.success('Review saved. No candidate communication was sent.')
                except WorkflowError as error:
                    st.error(str(error))
        for review in repo.list_reviews(eval_id):
            st.text(f"{review['created_at']} · {review['decision']}")
            if review['notes']:
                st.text(review['notes'])
