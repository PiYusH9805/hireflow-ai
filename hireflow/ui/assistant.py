"""Streamlit adapter. Agent never writes to the database itself."""

import streamlit as st

from hireflow.core.azure import check_connection, read_settings, safe_error
from hireflow.repositories.jobs import (
    save_job_for_owner,
    normalize_owner_email,
)
from hireflow.agents.jd_agent import ask_agent, draft_values
from hireflow.ui.voice import clear_voice, voice_request


def hiring_assistant(owner_email: str | None = None):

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
    st.title("Hiring Assistant")
    st.write("Describe the role. Review the agent's JD, request changes, then save your approved draft.")
    st.caption("Your requests are sent to your configured Azure deployment. Never enter API keys in chat.")
    try:
        settings = read_settings()
    except Exception as error:
        st.info(safe_error(error))
        st.code("AZURE_OPENAI_API_KEY=your_real_key_locally\n"
                "AZURE_OPENAI_ENDPOINT=https://YOUR-RESOURCE.openai.azure.com\n"
                "AZURE_OPENAI_DEPLOYMENT=your_exact_deployment_name", language="text")
        return

    left, right = st.columns(2)
    if left.button("Test Azure connection"):
        try:
            with st.spinner("Checking the configured deployment…"):
                result = check_connection()
            st.success(result)
        except Exception as error:
            st.error(safe_error(error))
    history = st.session_state.setdefault("hiring_history", [])
    if right.button("New hiring request", disabled=not history):
        clear_voice()
        for key in ("hiring_history", "hiring_reply", "hiring_saved_id", "hiring_error"):
            st.session_state.pop(key, None)
        st.rerun()
    st.caption("Chat and unsaved previews last for this browser session. Start a new request only after saving anything you need.")

    for item in history:
        with st.chat_message(item["role"]):
            st.text(item.get("display", item["content"]))

    reply = st.session_state.get("hiring_reply")
    saved_id = st.session_state.get("hiring_saved_id")
    if reply and reply.draft:
        draft = reply.draft
        with st.container(border=True):
            st.subheader("JD preview — review before saving")
            st.text(draft.title)
            st.text(f"{draft.department} | {draft.location} | {draft.work_mode} | {draft.employment_type}")
            st.text(f"Openings: {draft.openings} | Minimum experience: {draft.experience} year(s)")
            st.text("Required skills: " + ", ".join(draft.required_skills))
            st.text("Preferred skills: " + (", ".join(draft.preferred_skills) or "None"))
            st.text(draft.description)
            if st.button("Approve & save draft", type="primary", disabled=saved_id is not None):
                try:
                    saved_id = save_job_for_owner(
                        values=draft_values(draft),
                        owner_email=owner_email,
                    )
                    st.session_state["hiring_saved_id"] = saved_id
                    st.rerun()
                except ValueError:
                    st.error("This draft needs valid job fields. Ask the assistant to correct it.")
    if saved_id is not None:
        st.success(f"Job #{saved_id} saved in Manage jobs. No external publishing has occurred.")
        st.caption("Edit this saved job in Manage jobs, or start a new hiring request.")
    if st.session_state.get("hiring_error"):
        st.error(st.session_state["hiring_error"])

    spoken_request = voice_request(settings, disabled=saved_id is not None)
    typed_request = st.chat_input("Python developer ke liye JD create karo…", max_chars=6000,
                            disabled=saved_id is not None)
    request = spoken_request or typed_request
    if request:
        # A new instruction invalidates the old preview before making any request.
        st.session_state.pop("hiring_reply", None)
        st.session_state.pop("hiring_error", None)
        try:
            with st.spinner("Preparing your hiring draft…"):
                messages = [{"role": item["role"], "content": item["content"]} for item in history]
                new_reply = ask_agent(messages, request)
            history.extend([
                {"role": "user", "content": request},
                {"role": "assistant", "content": new_reply.model_dump_json(), "display": new_reply.message},
            ])
            st.session_state["hiring_reply"] = new_reply
        except Exception as error:
            st.session_state["hiring_error"] = safe_error(error)
        st.rerun()
