"""Keep Streamlit session state separate when the recruiter changes."""

from hireflow.repositories.jobs import normalize_owner_email

OWNER_KEY = '_hireflow_authenticated_owner'


def reset_recruiter_session(session, recruiter_email):
    """Clear all in-memory session values on first identity or account change.

    Called before rendering widgets. Durable database records are not changed.
    """
    owner = normalize_owner_email(recruiter_email)
    if session.get(OWNER_KEY) == owner:
        return False
    session.clear()
    session[OWNER_KEY] = owner
    return True
