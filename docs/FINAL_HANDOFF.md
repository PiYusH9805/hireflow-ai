# HireFlow AI v0.7.0 — Final Handoff

## What changed in this review

- Recovered `hireflow/repositories/applications.py` from the project's own Git object because the uploaded working tree had approval-repository code in the application-repository path.
- Restored application persistence and added recruiter-owned resume upload checks.
- Fixed the approval-service call so the approval ID, decision object and authenticated owner are passed to the repository correctly.
- Added approval-reference checks: a request cannot refer to another recruiter's job/application or an application belonging to a different selected job.
- Initialized the approvals table during normal application startup.
- Passed the verified recruiter identity into interview and scheduling pages and scoped repository operations to the recruiter's owned jobs/applications.
- Bound read-only MCP tools to the authenticated recruiter. The tool schema does not let the language model choose a different recruiter identity.
- Preserved the Windows process environment needed by the MCP child process.
- Updated dependency pins, the secrets example, `.gitignore`, README, architecture and deployment-readiness documentation.
- Added real SQLite approval integration tests.

## Validation performed in the build environment

- `python -m compileall -q app.py hireflow tests` — passed.
- Focused backend test selection — **85 tests passed**. It covers application ownership, job ownership, migrations, action policies, approval schemas/repository/service and a real SQLite approval workflow.
- The full Streamlit, LangGraph, LangChain and MCP application suite could not be run here because those runtime packages are not installed in the build container and package installation was unavailable. Run the complete suite on the target Windows machine after installing `requirements.txt`.
- No live Azure, Google OIDC or Google Calendar calls were made in this build validation.

## Important feature boundaries

This ZIP is a cleaned, reviewed development handoff, not a claim of production readiness.

- Local job management supports Draft and Archived states; external job-board publishing is not implemented.
- Resume parsing and matching are available; the recruiter remains responsible for reviewing source evidence and making candidate decisions.
- Interview preparation drafts are available. Google Calendar booking is a separate explicit action when Calendar OAuth is configured.
- A general Gmail email sender and assessment-delivery system are not implemented.
- Approval schemas, storage and service are present, but approval records are not yet the universal one-time gate for every sensitive workflow. Do not treat the ActionExecutor's boolean `approval_granted` parameter as proof of authorization.
- `AgentRegistry` and `AgentOrchestrator` are reusable foundations; the current application workflow still uses its explicit LangGraph/service routing path.
- SQLite, local resume storage, in-process processing and local OAuth tokens require additional production hardening.
- Existing legacy jobs with a null owner are preserved and are not automatically assigned to a recruiter.

## First launch after extracting

1. Restore your private `.env`, `.streamlit/secrets.toml`, and `data/` from your own local backup. None of those private files are packaged here.
2. Confirm Google OAuth redirect URI and the allow-listed recruiter email.
3. Install dependencies from `requirements.txt` inside the project's Windows virtual environment.
4. Run compileall and the full unit test suite.
5. Start Streamlit with `python -m streamlit run app.py`.

Keep local databases and credentials out of source ZIPs and chat uploads. If credentials from an earlier archive were real, rotate them before reusing the project.
