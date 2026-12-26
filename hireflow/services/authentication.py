
"""Google OIDC authentication and recruiter authorization."""

from collections.abc import Mapping

import streamlit as st


REQUIRED_OIDC_KEYS = (
    "redirect_uri",
    "cookie_secret",
    "client_id",
    "client_secret",
    "server_metadata_url",
)


def _get_secret_section(section_name: str) -> dict:
    """Read a TOML section without exposing secret values."""

    try:
        value = st.secrets.get(section_name, {})
    except Exception:
        return {}

    if isinstance(value, Mapping):
        return dict(value)

    return {}


def _get_user_claim(name: str, default=None):
    """Read one claim from Streamlit's verified OIDC user identity."""

    try:
        return getattr(st.user, name, default)
    except Exception:
        return default


def is_oidc_configured() -> bool:
    """Check that all required Google OIDC settings exist."""

    auth = _get_secret_section("auth")

    return all(
        isinstance(auth.get(key), str)
        and bool(auth[key].strip())
        for key in REQUIRED_OIDC_KEYS
    )


def get_allowed_emails() -> set[str]:
    """Read the exact recruiter email allow-list."""

    access = _get_secret_section("hireflow_access")
    emails = access.get("allowed_emails", [])

    if not isinstance(emails, (list, tuple)):
        return set()

    return {
        email.strip().casefold()
        for email in emails
        if isinstance(email, str) and email.strip()
    }


def get_current_user_email() -> str | None:
    """Return the authenticated user's normalized email."""

    if _get_user_claim("is_logged_in", False) is not True:
        return None

    email = _get_user_claim("email")

    if not isinstance(email, str):
        return None

    email = email.strip().casefold()

    return email or None


def is_recruiter_authorized() -> bool:
    """Require a verified Google identity and allow-listed email."""

    if not is_oidc_configured():
        return False

    if _get_user_claim("is_logged_in", False) is not True:
        return False

    # Google OIDC must explicitly confirm email verification.
    if _get_user_claim("email_verified", False) is not True:
        return False

    email = get_current_user_email()

    if not email:
        return False

    return email in get_allowed_emails()


def require_recruiter_access() -> str:
    """Show Google sign-in or block unauthorized access."""

    if not is_oidc_configured():

        st.title("HireFlow AI")
        st.caption("Recruitment workspace · secure sign-in")
        st.error(
            "Google authentication is not configured. "
            "Check .streamlit/secrets.toml."
        )
        st.info("Complete the Google OAuth setup in docs/GOOGLE_SIGN_IN.md, then restart the app.")
        st.stop()

    if _get_user_claim("is_logged_in", False) is not True:

        st.caption("HIREFLOW AI  /  RECRUITER WORKSPACE")
        left, right = st.columns([1.25, 1], gap="large")
        with left:
            st.title("Hiring, with clarity.")
            st.write("Bring job planning, candidate evidence and interview preparation together in one workspace.")
            st.caption("Review the evidence. Make the decision.")
        with right:
            with st.container(border=True):
                st.subheader("Welcome back")
                st.write("Sign in with your authorized Google account to continue.")
                st.button("Continue with Google", on_click=st.login, type="primary", width="stretch")
                st.caption("Access is limited to approved recruiter accounts.")

        st.stop()

    if not is_recruiter_authorized():

        st.title("Access denied")

        st.error(
            "This Google account is not authorized "
            "to access the HireFlow AI recruiter workspace."
        )

        st.button(
            "Sign out",
            on_click=st.logout,
            use_container_width=True,
        )

        st.stop()

    email = get_current_user_email()

    if not email:
        st.error("Unable to verify recruiter identity.")
        st.stop()

    return email


def render_logout_button() -> None:
    """Render the authenticated recruiter's logout control."""

    st.caption("Google account authenticated")

    st.button(
        "Sign out",
        key="recruiter_logout",
        on_click=st.logout,
        use_container_width=True,
    )
