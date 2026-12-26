
"""
HireFlow AI - Main Application

Responsibilities:
- Google OIDC recruiter authentication
- Recruiter-specific session management
- Database initialization
- Recruiter-owned job retrieval
- Recruitment workspace navigation
- Secure job creation and management
"""

import sqlite3

import streamlit as st
from streamlit import config as st_config


# --------------------------------------------------
# 1. DATABASE IMPORTS
# --------------------------------------------------

from hireflow.repositories.jobs import (
    init_database,
    list_jobs,
    list_jobs_for_owner,
    normalize_owner_email,
)

from hireflow.repositories.applications import (
    init_applications,
)

from hireflow.repositories.interviews import (
    init_interviews,
)

from hireflow.repositories.scheduling import (
    init_scheduling,
)

from hireflow.repositories.approvals import (
    init_approvals,
)


# --------------------------------------------------
# 2. AUTHENTICATION IMPORTS
# --------------------------------------------------

from hireflow.services.authentication import (
    require_recruiter_access,
    render_logout_button,
)


# --------------------------------------------------
# 3. UI IMPORTS
# --------------------------------------------------

from hireflow.ui.theme import apply_theme

from hireflow.ui.overview import (
    overview,
    architecture_page,
)

from hireflow.ui.jobs import (
    job_form,
    manage_jobs,
)

from hireflow.ui.assistant import (
    hiring_assistant,
)

from hireflow.ui.mcp_assistant import (
    mcp_assistant_page,
)

from hireflow.ui.applications import (
    applications_page,
)

from hireflow.ui.interviews import (
    interviews_page,
)

from hireflow.ui.scheduling import (
    scheduling_page,
)
from hireflow.ui.gmail import gmail_page
from hireflow.ui.offers import offers_page


# --------------------------------------------------
# 4. STREAMLIT CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="HireFlow AI",
    page_icon="🌱",
    layout="wide",
)

apply_theme()


# --------------------------------------------------
# 5. STREAMLIT TEST MODE
# --------------------------------------------------

def _is_streamlit_test() -> bool:
    """
    AppTest sets global.appTest automatically.

    Test mode uses a test identity so that UI tests
    can run without real Google credentials.

    Normal application execution always requires
    verified Google authentication.
    """

    try:
        return bool(
            st_config.get_option("global.appTest")
        )

    except Exception:
        return False


# --------------------------------------------------
# 6. RESET USER-SPECIFIC SESSION DATA
# --------------------------------------------------

def _reset_recruiter_session(recruiter_email: str) -> None:
    """Reset app state before widgets are rendered if the recruiter changed."""
    from hireflow.services.session_security import reset_recruiter_session
    reset_recruiter_session(st.session_state, recruiter_email)


# --------------------------------------------------
# 7. MAIN APPLICATION
# --------------------------------------------------

def main():

    # ----------------------------------------------
    # STEP 1: AUTHENTICATE RECRUITER
    # ----------------------------------------------

    if _is_streamlit_test():

        recruiter_email = "test@example.com"

    else:

        recruiter_email = require_recruiter_access()

    # Normalize the verified recruiter email.
    recruiter_email = normalize_owner_email(
        recruiter_email
    )

    # Reset previous recruiter's assistant data.
    _reset_recruiter_session(
        recruiter_email
    )

    # ----------------------------------------------
    # STEP 2: INITIALIZE DATABASE
    # ----------------------------------------------

    init_database()
    init_applications()
    init_interviews()
    init_scheduling()
    init_approvals()

    # ----------------------------------------------
    # STEP 3: LOAD AUTHORIZED JOBS
    # ----------------------------------------------

    if _is_streamlit_test():

        # Keep existing legacy records available
        # for UI test fixtures.
        jobs = list_jobs()

    else:

        # Normal users only receive their owned jobs.
        jobs = list_jobs_for_owner(
            recruiter_email
        )

    # ----------------------------------------------
    # STEP 4: RESTORE NAVIGATION STATE
    # ----------------------------------------------

    if "next_page" in st.session_state:

        st.session_state["page"] = (
            st.session_state.pop("next_page")
        )

    # ----------------------------------------------
    # STEP 5: SIDEBAR NAVIGATION
    # ----------------------------------------------

    with st.sidebar:

        st.title("HireFlow AI")

        st.caption(
            "RECRUITMENT & ONBOARDING"
        )

        st.caption(
            f"Recruiter: {recruiter_email}"
        )

        if not _is_streamlit_test():

            render_logout_button()

        st.divider()

        page = st.radio(
            "Workspace",
            [
                "Overview",
                "Hiring Assistant",
                "MCP Assistant",
                "Create job",
                "Manage jobs",
                "Applications",
                "Interviews",
                "Scheduling",
                "Offer & onboarding",
                "Recruiter email",
                "System & models",
            ],
            key="page",
        )

        st.divider()

        st.caption(
            "v0.7.0 · Local workspace"
        )

        st.caption(
            "AI prepares the evidence. You make the decision."
        )

    # ----------------------------------------------
    # STEP 6: DISPLAY NOTIFICATIONS
    # ----------------------------------------------

    notice = st.session_state.pop(
        "notice",
        None,
    )

    if notice:
        st.success(notice)

    # ----------------------------------------------
    # STEP 7: PAGE ROUTING
    # ----------------------------------------------

    if page == "Overview":

        overview(jobs, owner_email=recruiter_email)

    # ----------------------------------------------
    # HIRING ASSISTANT
    # ----------------------------------------------

    elif page == "Hiring Assistant":

        hiring_assistant(
            owner_email=recruiter_email
        )

    # ----------------------------------------------
    # CENTRAL MCP / JARVIS ASSISTANT
    # ----------------------------------------------

    elif page == "MCP Assistant":

        mcp_assistant_page(
            owner_email=recruiter_email
        )

    elif page == "Offer & onboarding":
        offers_page(recruiter_email)

    elif page == "Recruiter email":
        gmail_page(recruiter_email)

    # ----------------------------------------------
    # CREATE JOB
    # ----------------------------------------------

    elif page == "Create job":

        st.title("Create a job")

        st.write(
            "Define the role and its evaluation criteria."
        )

        job_form(
            owner_email=recruiter_email
        )

    # ----------------------------------------------
    # MANAGE JOBS
    # ----------------------------------------------

    elif page == "Manage jobs":

        manage_jobs(
            jobs=jobs,
            owner_email=recruiter_email,
        )

    # ----------------------------------------------
    # APPLICATIONS
    # ----------------------------------------------

    elif page == "Applications":

        if _is_streamlit_test():

            applications_page(jobs)

        else:

            applications_page(
                jobs,
                owner_email=recruiter_email,
            )

    # ----------------------------------------------
    # INTERVIEWS
    # ----------------------------------------------

    elif page == "Interviews":

        interviews_page(owner_email=recruiter_email)

    # ----------------------------------------------
    # SCHEDULING
    # ----------------------------------------------

    elif page == "Scheduling":

        scheduling_page(owner_email=recruiter_email)

    # ----------------------------------------------
    # SYSTEM AND MODELS
    # ----------------------------------------------

    elif page == "System & models":

        architecture_page()


# --------------------------------------------------
# 8. APPLICATION ENTRY POINT
# --------------------------------------------------

try:

    main()

except (sqlite3.Error, OSError):

    st.error(
        "Local storage could not be accessed. "
        "Check folder permissions and available disk space. "
        "Do not delete your database."
    )
