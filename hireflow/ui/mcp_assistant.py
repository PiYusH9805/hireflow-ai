
"""
HireFlow AI - Central JARVIS Assistant UI

Supports:
- Natural-language recruitment questions
- Job listing and job details
- JD generation and approval-based saving
- Resume screening preview and approval
- Candidate comparison with evidence
- Conversation memory
"""

import asyncio
import streamlit as st

from hireflow.core.azure import safe_error, read_settings
from hireflow.ui.voice import clear_voice, voice_request
from hireflow.schemas.jd import JobDraft
from hireflow.schemas.assistant import ScreeningPreview
from hireflow.schemas.comparison import CandidateComparisonResult

from hireflow.services.assistant_memory import (
    add_message,
    clear_history,
    normalize_history,
)

from hireflow.services.job_action_agent import (
    save_approved_job_draft,
)

from hireflow.services.screening_assistant import (
    run_job_screening,
)

from hireflow.repositories.jobs import normalize_owner_email

from hireflow.workflows.assistant_workflow import (
    run_assistant_workflow,
)


# --------------------------------------------------
# 1. DISPLAY JOB DESCRIPTION PREVIEW
# --------------------------------------------------

def render_job_draft(owner_email: str):
    """Display and save an approved recruiter-owned JD."""

    pending_draft = st.session_state.get("mcp_pending_draft")

    if not pending_draft:
        return

    try:
        preview_draft = JobDraft.model_validate(pending_draft)
    except Exception:
        st.session_state.pop("mcp_pending_draft", None)
        st.error("Invalid job preview. Generate the description again.")
        return

    with st.container(border=True):
        st.subheader("Job Description Preview")
        st.markdown(f"### {preview_draft.title}")

        st.write(f"**Department:** {preview_draft.department}")
        st.write(f"**Location:** {preview_draft.location}")
        st.write(f"**Work mode:** {preview_draft.work_mode}")
        st.write(f"**Employment type:** {preview_draft.employment_type}")
        st.write(f"**Openings:** {preview_draft.openings}")
        st.write(f"**Experience:** {preview_draft.experience} year(s)")

        st.write("**Required skills**")
        st.write(", ".join(preview_draft.required_skills))

        st.write("**Preferred skills**")
        st.write(", ".join(preview_draft.preferred_skills) or "None")

        st.write("**Job description**")
        st.write(preview_draft.description)

        st.warning(
            "Review the complete job description. "
            "Approval creates a Draft and does not publish it externally."
        )

        if st.button(
            "Approve & Save Draft",
            type="primary",
            key="approve_mcp_job_draft",
        ):
            try:
                approved_draft = JobDraft.model_validate(
                    st.session_state["mcp_pending_draft"]
                )

                with st.spinner("Saving your approved job draft..."):
                    saved_id = save_approved_job_draft(
                        draft=approved_draft,
                        owner_email=owner_email,
                    )

            except Exception as error:
                st.error(safe_error(error))
            else:
                st.session_state.pop("mcp_pending_draft", None)
                st.session_state["mcp_jd_agent_history"] = []
                st.session_state["notice"] = (
                    f"Job #{saved_id} successfully saved as a Draft."
                )
                st.session_state["next_page"] = "Manage jobs"
                st.rerun()


# --------------------------------------------------
# 2. DISPLAY SCREENING PREVIEW
# --------------------------------------------------

def render_screening_preview(owner_email: str):
    """Display screening counts and wait for recruiter approval."""

    pending = st.session_state.get("mcp_pending_screening_preview")

    if not pending:
        return

    try:
        preview = ScreeningPreview.model_validate(pending)
    except Exception:
        st.session_state.pop("mcp_pending_screening_preview", None)
        st.error("Invalid screening preview. Please create it again.")
        return

    with st.container(border=True):
        st.subheader("Resume Screening Preview")
        st.markdown(f"### {preview.job_title}")
        st.caption(f"Job ID: {preview.job_id}")

        col1, col2, col3 = st.columns(3)

        col1.metric("Total applications", preview.total_applications)
        col2.metric("Eligible resumes", preview.eligible_count)
        col3.metric("Skipped", sum(preview.skipped_counts.values()))

        if preview.skipped_counts:
            with st.expander("Skipped application details"):
                for status, count in preview.skipped_counts.items():
                    st.write(f"{status}: {count}")

        if preview.eligible_count == 0:
            st.info("There are no eligible resumes to process.")
        else:
            st.warning(
                f"{preview.eligible_count} resumes will be sent "
                "to your configured Azure models for parsing "
                "and evidence-based matching. Review the data "
                "authorization requirements before proceeding."
            )

            left, right = st.columns(2)

            if left.button(
                "Confirm & Analyse Resumes",
                type="primary",
                key="confirm_batch_screening",
            ):
                try:
                    current_preview = ScreeningPreview.model_validate(
                        st.session_state["mcp_pending_screening_preview"]
                    )

                    with st.spinner(
                        "Processing resumes. Please do not close the app..."
                    ):
                        result = run_job_screening(
                            job_id=current_preview.job_id,
                            owner_email=owner_email,
                            application_ids=(
                                current_preview.eligible_application_ids
                            ),
                        )

                except Exception as error:
                    st.error(
                        "Screening could not be completed: "
                        + safe_error(error)
                    )
                else:
                    st.session_state["mcp_screening_result"] = result
                    st.session_state.pop(
                        "mcp_pending_screening_preview",
                        None,
                    )
                    st.rerun()

            if right.button(
                "Cancel Screening",
                key="cancel_batch_screening",
            ):
                st.session_state.pop(
                    "mcp_pending_screening_preview",
                    None,
                )
                st.info("Screening request cancelled.")
                st.rerun()


# --------------------------------------------------
# 3. DISPLAY SCREENING RESULTS
# --------------------------------------------------

def render_screening_results():
    """Display a safe summary of the completed batch."""

    result = st.session_state.get("mcp_screening_result")

    if not result:
        return

    with st.container(border=True):
        st.subheader("Resume Screening Results")

        st.write(f"**Job:** {result.get('job_title', 'Unknown')}")

        col1, col2, col3 = st.columns(3)

        col1.metric("Attempted", result.get("attempted", 0))
        col2.metric("Completed", result.get("completed_count", 0))
        col3.metric("Failed", result.get("failed_count", 0))

        if result.get("failed_applications"):
            with st.expander("Failed screening records"):
                for item in result["failed_applications"]:
                    st.write(f"Application #{item['application_id']}")
                    st.caption(item["message"])

        st.info(
            "Screening results are saved in Applications. "
            "Review supporting resume evidence before making "
            "any candidate decision."
        )

        if st.button("Dismiss Results", key="dismiss_screening_results"):
            st.session_state.pop("mcp_screening_result", None)
            st.rerun()


# --------------------------------------------------
# 4. DISPLAY CANDIDATE COMPARISON
# --------------------------------------------------

def render_candidate_comparison():
    """Display evidence-based comparison of candidates."""

    stored_result = st.session_state.get("mcp_comparison_result")

    if not stored_result:
        return

    try:
        result = CandidateComparisonResult.model_validate(stored_result)
    except Exception:
        st.session_state.pop("mcp_comparison_result", None)
        st.error("Invalid comparison result. Please run the comparison again.")
        return

    with st.container(border=True):
        st.subheader("Candidate Comparison")

        st.markdown(f"### {result.job_title}")
        st.caption(f"Job ID: {result.job_id}")

        st.info(
            "This comparison summarizes available evaluation evidence. "
            "It does not automatically rank, accept, or reject candidates."
        )

        # Candidate summary
        st.write("**Candidates compared**")

        for candidate in result.candidates:
            st.write(
                f"- {candidate.candidate_label} "
                f"(Application #{candidate.application_id})"
            )

        # Criterion-wise comparison table
        st.write("**Criterion-wise comparison**")

        if result.criteria_comparison:
            rows = []

            for criterion in result.criteria_comparison:
                row = {
                    "Criterion": criterion.criterion_name,
                }

                for candidate in result.candidates:
                    key = str(candidate.application_id)
                    row[candidate.candidate_label] = (
                        criterion.candidate_statuses.get(
                            key,
                            "unverified",
                        ).title()
                    )

                rows.append(row)

            st.dataframe(
                rows,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.warning(
                "Criterion-wise comparison data is not available "
                "in the stored evaluations."
            )

        # Individual evidence and explanations
        st.write("**Candidate evidence details**")

        for candidate in result.candidates:
            with st.expander(
                f"{candidate.candidate_label} "
                f"(Application #{candidate.application_id})"
            ):
                if not candidate.assessments:
                    st.info("No criterion assessments are available.")
                    continue

                for assessment in candidate.assessments:
                    st.markdown(f"**Criterion:** {assessment.criterion_id}")

                    status = assessment.status.title()

                    if assessment.status == "supported":
                        st.success(f"Status: {status}")
                    elif assessment.status == "partial":
                        st.warning(f"Status: {status}")
                    elif assessment.status == "contradicted":
                        st.error(f"Status: {status}")
                    else:
                        st.info(f"Status: {status}")

                    st.write(assessment.explanation)

                    if assessment.evidence:
                        st.caption("Evidence")
                        for evidence_item in assessment.evidence:
                            st.write(f"- {evidence_item}")

                    st.divider()

        if result.limitations:
            with st.expander("Comparison limitations"):
                for limitation in result.limitations:
                    st.write(f"- {limitation}")

        if result.approval_required:
            st.warning(
                "Further recruiter review is required before "
                "taking any consequential action."
            )

        if st.button(
            "Dismiss Comparison",
            key="dismiss_candidate_comparison",
        ):
            st.session_state.pop("mcp_comparison_result", None)
            st.rerun()


# --------------------------------------------------
# 5. MAIN ASSISTANT PAGE
# --------------------------------------------------

def mcp_assistant_page(owner_email: str):

    # Authenticated recruiter validation
    if not owner_email:
        st.error("Authenticated recruiter identity is required.")
        return

    try:
        owner_email = normalize_owner_email(owner_email)
    except ValueError as error:
        st.error(str(error))
        return

    if st.session_state.pop('voice_clear_pending', False):
        clear_voice()

    # Page header: visual status panel plus a clear action boundary.
    left, right = st.columns([1, 1.7], vertical_alignment="center")
    with left:
        st.markdown('''
        <section class="hf-assistant-card">
          <div class="hf-orb" aria-hidden="true"></div>
          <div class="hf-status">Recruiter workspace</div>
          <h2>HireFlow Command Center</h2>
          <p>I can inspect hiring data, draft roles, prepare screening previews and compare evaluated candidates with evidence.</p>
        </section>
        ''', unsafe_allow_html=True)
    with right:
        st.title("Your hiring copilot")
        st.write("Ask in English or Hinglish. I use only your authorized HireFlow records and show a review step before any consequential action.")
        st.markdown('''<div class="hf-capabilities"><span>Job data</span><span>JD drafting</span><span>Screening preview</span><span>Evidence comparison</span></div>''', unsafe_allow_html=True)
        st.caption("Examples: “Show active jobs”, “Python Developer JD banao”, or “Job ID 3 ke candidates compare karo”.")

    # Initialize session memory
    if "mcp_chat_history" not in st.session_state:
        st.session_state["mcp_chat_history"] = []

    if "mcp_jd_agent_history" not in st.session_state:
        st.session_state["mcp_jd_agent_history"] = []

    history = normalize_history(
        st.session_state["mcp_chat_history"],
        max_messages=12,
    )

    st.session_state["mcp_chat_history"] = history

    # Clear conversation
    if st.button(
        "Clear conversation",
        key="clear_mcp_conversation",
    ):
        st.session_state["mcp_chat_history"] = clear_history()
        st.session_state["mcp_jd_agent_history"] = []
        clear_voice()

        for key in (
            "mcp_pending_draft",
            "mcp_pending_screening_preview",
            "mcp_screening_result",
            "mcp_comparison_result",
            "mcp_suggested_page",
            "mcp_suggested_application",
            "mcp_suggested_email",
        ):
            st.session_state.pop(key, None)

        st.rerun()

    st.caption(
        "Recent conversation is maintained in this browser session."
    )

    # Display chat history
    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Display existing workflows
    render_job_draft(owner_email)
    render_screening_preview(owner_email)
    render_screening_results()
    render_candidate_comparison()

    destination = st.session_state.get("mcp_suggested_page")
    if destination in {"Interviews", "Scheduling", "Manage jobs", "Recruiter email", "Offer & onboarding"}:
        if st.button(f"Open {destination}", key="mcp_open_suggested_page", type="primary"):
            st.session_state.pop("mcp_suggested_page", None)
            app_id = st.session_state.pop("mcp_suggested_application", None)
            email_draft = st.session_state.pop("mcp_suggested_email", None)
            if destination == "Recruiter email" and email_draft:
                st.session_state["gmail_handoff"] = email_draft
            if app_id is not None:
                st.session_state["handoff_application_id"] = app_id
            st.session_state["next_page"] = destination
            st.rerun()

    # Audio is sent for transcription only after the user clicks convert;
    # the reviewed transcript goes through the same assistant workflow as text.
    try:
        voice_settings = read_settings()
    except Exception:
        voice_settings = {}
    spoken_question = voice_request(voice_settings)
    typed_question = st.chat_input(
        "Ask HireFlow: Compare candidates for job 3...",
        max_chars=2000,
    )
    question = spoken_question or typed_question

    if not question:
        return
    if len(question) > 2000:
        st.error('The assistant accepts up to 2,000 characters. Shorten the reviewed transcript and try again.')
        # Keep the transcript available for editing instead of clearing it.
        st.session_state.pop('voice_clear_pending', None)
        return

    # New commands invalidate stale pending previews.
    st.session_state.pop("mcp_pending_draft", None)
    st.session_state.pop("mcp_pending_screening_preview", None)
    st.session_state.pop("mcp_suggested_page", None)
    st.session_state.pop("mcp_suggested_application", None)
    st.session_state.pop("mcp_suggested_email", None)

    jd_history = st.session_state.get(
        "mcp_jd_agent_history",
        [],
    )

    # Execute central workflow
    try:
        with st.spinner("HireFlow is understanding your request..."):

            response = asyncio.run(
                run_assistant_workflow(
                    question=question,
                    conversation_history=history,
                    jd_agent_history=jd_history,
                    owner_email=owner_email,
                )
            )

        answer = response.message
        if response.next_page:
            st.session_state["mcp_suggested_page"] = response.next_page
            if response.email_draft:
                st.session_state["mcp_suggested_email"] = response.email_draft
            if response.application_id is not None:
                st.session_state["mcp_suggested_application"] = response.application_id

        # Preserve JD conversation history.
        st.session_state["mcp_jd_agent_history"] = (
            response.jd_agent_history
        )

        # Save new job draft preview.
        if response.draft is not None:
            st.session_state["mcp_pending_draft"] = (
                response.draft.model_dump()
            )

        # Save new screening preview.
        if response.screening_preview is not None:
            st.session_state["mcp_pending_screening_preview"] = (
                response.screening_preview.model_dump()
            )

        # Save candidate comparison result.
        if response.comparison_result is not None:
            st.session_state["mcp_comparison_result"] = (
                response.comparison_result.model_dump()
            )

    except Exception as error:
        answer = safe_error(error)

    # Update chat history
    history = add_message(
        history,
        "user",
        question,
        max_messages=12,
    )

    history = add_message(
        history,
        "assistant",
        answer,
        max_messages=12,
    )

    st.session_state["mcp_chat_history"] = history

    st.rerun()
