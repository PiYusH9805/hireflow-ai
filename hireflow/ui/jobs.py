
"""
HireFlow AI - Secure Job Management UI

Features:
- Create recruiter-owned job drafts
- Edit owned job drafts
- Archive and restore owned jobs
- Prevent access to jobs owned by another recruiter
"""

import streamlit as st

from hireflow.repositories.jobs import (
    save_job_for_owner,
    change_status_for_owner,
    normalize_owner_email,
)

from hireflow.services.jd_revision import generate_revision, save_revision
from hireflow.core.azure import safe_error

from hireflow.schemas.jobs import (
    WORK_MODES,
    EMPLOYMENT_TYPES,
)


# --------------------------------------------------
# 1. CREATE OR EDIT JOB FORM
# --------------------------------------------------

def job_form(
    job: dict | None = None,
    owner_email: str | None = None,
):
    """Create or edit a job belonging to the recruiter."""

    if not owner_email:
        st.error(
            "Authenticated recruiter identity is required "
            "before saving a job."
        )
        return

    try:
        owner_email = normalize_owner_email(owner_email)
    except ValueError as error:
        st.error(str(error))
        return

    current = job or {}

    # Verify that an existing job belongs to this recruiter.
    if job and (
        job.get("owner_email", "").strip().casefold()
        != owner_email
    ):
        st.error("You are not authorized to edit this job.")
        return

    form_key = (
        f"edit_{job['id']}_{job['revision']}"
        if job
        else "create_job"
    )

    with st.form(form_key):

        left, right = st.columns(2)

        title = left.text_input(
            "Job title",
            value=current.get("title", ""),
            max_chars=120,
            placeholder="e.g. Data Scientist",
        )

        department = right.text_input(
            "Department",
            value=current.get("department", ""),
            max_chars=100,
            placeholder="e.g. Data & Analytics",
        )

        location = left.text_input(
            "Location / eligible region",
            value=current.get("location", ""),
            max_chars=150,
            placeholder="e.g. Bengaluru, India",
        )

        work_mode = right.selectbox(
            "Work mode",
            WORK_MODES,
            index=WORK_MODES.index(
                current.get("work_mode", "On-site")
            ),
        )

        employment_type = left.selectbox(
            "Employment type",
            EMPLOYMENT_TYPES,
            index=EMPLOYMENT_TYPES.index(
                current.get("employment_type", "Full-time")
            ),
        )

        openings = right.number_input(
            "Number of openings",
            min_value=1,
            max_value=1000,
            value=current.get("openings", 1),
            step=1,
        )

        experience = left.number_input(
            "Minimum relevant experience (years)",
            min_value=0,
            max_value=50,
            value=current.get("experience", 0),
            step=1,
            help="Use 0 when prior work experience is not required.",
        )

        required_skills = st.text_area(
            "Required skills",
            value=", ".join(
                current.get("required_skills", [])
            ),
            placeholder="Python, SQL, Statistics",
            max_chars=6000,
        )

        preferred_skills = st.text_area(
            "Preferred skills (optional)",
            value=", ".join(
                current.get("preferred_skills", [])
            ),
            placeholder="FastAPI, Azure",
            max_chars=6000,
        )

        description = st.text_area(
            "Job description",
            value=current.get("description", ""),
            height=200,
            max_chars=15000,
            placeholder=(
                "Describe the role, responsibilities "
                "and relevant qualifications."
            ),
        )

        st.caption(
            "The job will be saved as a local draft. "
            "No external job posting will occur."
        )

        submitted = st.form_submit_button(
            "Save changes" if job else "Save job draft",
            type="primary",
        )

    # --------------------------------------------------
    # 2. SAVE APPROVED JOB DATA
    # --------------------------------------------------

    if submitted:

        values = {
            "title": title,
            "department": department,
            "location": location,
            "work_mode": work_mode,
            "employment_type": employment_type,
            "openings": int(openings),
            "experience": int(experience),
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "description": description,
        }

        try:

            job_id = save_job_for_owner(
                values=values,
                owner_email=owner_email,
                job_id=current.get("id"),
                revision=current.get("revision"),
            )

        except ValueError as error:

            st.error(str(error))

        else:

            st.session_state["notice"] = (
                f"Job #{job_id} "
                f"{'updated' if job else 'saved as a draft'}."
            )

            st.session_state["next_page"] = "Manage jobs"
            st.session_state["focus_job"] = job_id

            st.rerun()


# --------------------------------------------------
# 3. MANAGE RECRUITER-OWNED JOBS
# --------------------------------------------------

def manage_jobs(
    jobs: list[dict],
    owner_email: str | None = None,
):
    """Display and manage only the authenticated recruiter's jobs."""

    st.title("Manage jobs")

    if not owner_email:
        st.error(
            "Authenticated recruiter identity is required."
        )
        return

    try:
        owner_email = normalize_owner_email(owner_email)
    except ValueError as error:
        st.error(str(error))
        return

    # Fail closed: never display another recruiter's records.
    owned_jobs = [
        job
        for job in jobs
        if isinstance(job.get("owner_email"), str)
        and job["owner_email"].strip().casefold() == owner_email
    ]

    st.write(
        "Review your job drafts, edit requirements "
        "or archive roles you no longer need."
    )

    if not owned_jobs:

        st.info(
            "No jobs are currently assigned to your recruiter account."
        )

        st.caption(
            "Older jobs without an assigned owner are hidden. "
            "They must be explicitly verified and assigned before access."
        )

        return

    # --------------------------------------------------
    # 4. SEARCH AND FILTER
    # --------------------------------------------------

    left, right = st.columns([3, 1])

    query = left.text_input(
        "Search title, department or location",
        placeholder="Search your jobs...",
        key="jobs_filter_query",
    )

    status = right.selectbox(
        "Status",
        ("All", "Draft", "Archived"),
        key="jobs_filter_status",
    )

    filtered = [
        job
        for job in owned_jobs
        if (
            status == "All"
            or job["status"] == status
        )
        and query.casefold().strip()
        in " ".join([
            job["title"],
            job["department"],
            job["location"],
        ]).casefold()
    ]

    if not filtered:

        st.info(
            "No jobs match this view. Adjust your filters "
            "or create a new job."
        )
        return

    # --------------------------------------------------
    # 5. SELECT JOB
    # --------------------------------------------------

    by_id = {
        job["id"]: job
        for job in filtered
    }

    focus = st.session_state.pop(
        "focus_job",
        None,
    )

    if focus in by_id:
        st.session_state["selected_job"] = focus

    if st.session_state.get("selected_job") not in by_id:
        st.session_state["selected_job"] = filtered[0]["id"]

    job_id = st.selectbox(
        "Choose a job",
        list(by_id),
        key="selected_job",
        format_func=lambda key: (
            f"#{key} · {by_id[key]['title']} "
            f"· {by_id[key]['status']}"
        ),
    )

    job = by_id[job_id]

    # --------------------------------------------------
    # 6. JOB OVERVIEW
    # --------------------------------------------------

    with st.container(border=True):

        st.subheader("Role overview")

        st.text(job["title"])

        st.text(
            f"{job['department']} | "
            f"{job['location']} | "
            f"{job['work_mode']} | "
            f"{job['employment_type']}"
        )

        st.caption(
            f"Status: {job['status']} · "
            f"Created: {job['created_at'][:10]} (UTC)"
        )

        st.write(
            f"{job['openings']} planned opening(s) · "
            f"{job['experience']} minimum year(s) "
            "of relevant experience"
        )

        st.write("Required skills")
        st.text(", ".join(job["required_skills"]))

        st.write("Preferred skills")
        st.text(
            ", ".join(job["preferred_skills"])
            or "None specified"
        )

        st.write("Job description")
        st.text(job["description"])

    # --------------------------------------------------
    # 7. EDIT JOB
    # --------------------------------------------------

    if job["status"] == "Draft":

        with st.expander("Edit this draft"):

            job_form(
                job=job,
                owner_email=owner_email,
            )

        with st.expander("Suggest an AI revision"):
            st.caption("The current job and your instructions are sent to Azure. Review all claims: AI can make mistakes. Only the description can be saved here.")
            with st.form(f"jd_revision_form_{job_id}"):
                instructions = st.text_area("What should improve?", max_chars=1200,
                    placeholder="Make the responsibilities clearer without changing requirements.")
                consent = st.checkbox("I approve sending this job and my instructions to Azure.")
                generate = st.form_submit_button("Generate revision suggestion")
            if generate:
                st.session_state.pop("jd_revision_preview", None)
                st.session_state.pop(f"jd_revision_approve_{job_id}", None)
                if not consent:
                    st.warning("Approve Azure processing before generating a suggestion.")
                else:
                    try:
                        with st.spinner("Preparing a revision suggestion…"):
                            preview, message = generate_revision(job_id, owner_email, instructions)
                        if preview:
                            st.session_state["jd_revision_preview"] = preview
                        else:
                            st.info(message)
                    except Exception as error:
                        st.error(safe_error(error))
            preview = st.session_state.get("jd_revision_preview")
            if isinstance(preview, dict) and preview.get('job_id') == job_id and preview.get('owner') == owner_email:
                if preview.get('revision') != job['revision']:
                    st.warning("The job changed. Generate a new suggestion before saving.")
                else:
                    st.write("Current description")
                    st.text(preview['original'])
                    st.write("Suggested description")
                    st.text(preview['description'])
                    reviewed = st.checkbox("I reviewed the suggestion and approve updating this job description.", key=f"jd_revision_approve_{job_id}")
                    if st.button("Save approved revision", disabled=not reviewed, key=f"save_jd_revision_{job_id}"):
                        try:
                            save_revision(preview, owner_email, approved=True)
                            st.session_state.pop("jd_revision_preview", None)
                            st.session_state["notice"] = f"Job #{job_id} description updated."
                            st.session_state["focus_job"] = job_id
                            st.rerun()
                        except Exception as error:
                            st.error(safe_error(error))

    else:

        st.info(
            "Restore this job to a draft before editing it."
        )

    # --------------------------------------------------
    # 8. ARCHIVE OR RESTORE JOB
    # --------------------------------------------------

    target = (
        "Archived"
        if job["status"] == "Draft"
        else "Draft"
    )

    label = (
        "Archive job"
        if target == "Archived"
        else "Restore to draft"
    )

    st.caption(
        "Archiving keeps the job and its requirements. "
        "It does not delete the record."
    )

    if st.button(
        label,
        key=f"status_{job_id}",
    ):

        try:

            change_status_for_owner(
                job_id=job_id,
                revision=job["revision"],
                status=target,
                owner_email=owner_email,
            )

        except ValueError as error:

            st.error(str(error))

        else:

            st.session_state["notice"] = (
                f"Job #{job_id} "
                f"{'archived' if target == 'Archived' else 'restored to draft'}."
            )

            st.rerun()
