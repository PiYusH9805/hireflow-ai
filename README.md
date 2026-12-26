# HireFlow AI

[MIT license](LICENSE) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Architecture](docs/ARCHITECTURE.md) · [Changelog](CHANGELOG.md)

Maintained by [Piyush Sharma](https://github.com/PiYusH9805). For a first contribution, [run the offline tests](CONTRIBUTING.md#run-the-offline-tests) without setting up cloud accounts or uploading resumes.

**Version 0.7.0 — AI-assisted recruitment workspace with recruiter-scoped data, evidence-based resume screening, interview preparation, scheduling, and a read-only MCP assistant.**

HireFlow AI is a local Streamlit application for recruiters. AI prepares structured drafts and evidence; the recruiter reviews the information and makes hiring decisions. It is not an autonomous hiring decision system and is not yet certified for public production deployment.

## 1. What is implemented

| Area | Current capability |
|---|---|
| Recruiter access | Google OpenID Connect sign-in with an exact email allow-list |
| Job management | Create and save job drafts, view/update/archive recruiter-owned jobs |
| Hiring assistant | Natural-language JD drafting, clarification, conversation history, and voice transcription |
| Resume intake | PDF/DOCX upload, bounded text extraction, duplicate detection, source preview |
| Screening | Resume parsing, hybrid evidence retrieval, criterion-by-criterion matching, source references |
| Candidate review | Versioned evaluation history and recruiter-entered review decisions |
| Candidate comparison | Compare eligible candidates using available evaluation evidence; no automatic selection |
| Interview preparation | Interview question bank, evidence guidance, invitation text draft |
| Scheduling | Deterministic slot proposals and explicit Google Calendar event confirmation |
| MCP assistant | Read-only job details and aggregate application status, restricted to the authenticated recruiter's records |
| Audit foundation | Recruiter-scoped approval request schema, SQLite repository, and service; this service is not yet the universal execution gate for every UI action |

## 2. Windows setup

Use Python 3.13 and PowerShell. If you already have the repository open, skip the first two commands.

```powershell
git clone https://github.com/PiYusH9805/hireflow-ai.git
cd hireflow-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If a compatible `.venv` already exists, you can keep it and run the pip install command to update its packages.

## 3. Configure Azure OpenAI

Copy `.env.example` to `.env` only if `.env` does not already exist. Keep your existing working `.env` whenever possible. Fill in the real values locally:

```dotenv
AZURE_OPENAI_API_KEY=your-private-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_DEPLOYMENT=your-chat-deployment
AZURE_EMBEDDING_DEPLOYMENT=your-embedding-deployment
AZURE_TRANSCRIPTION_DEPLOYMENT=your-transcription-deployment
```

The transcription deployment is only needed for voice-to-text. Optional model-specific overrides are listed in `.env.example`. Do not paste keys into chat or commit `.env`.

## 4. Configure Google recruiter login

1. In Google Cloud Console, create an OAuth client for a web application.
2. Add `http://localhost:8501/oauth2callback` as an authorized redirect URI for local use.
3. Copy `.streamlit/secrets.example.toml` to `.streamlit/secrets.toml`.
4. Enter your Google OAuth `client_id`, `client_secret`, a long random `cookie_secret`, and the exact recruiter email allow-list.
5. Keep `.streamlit/secrets.toml` private. For a hosted deployment, configure the redirect URI and secrets for that host rather than reusing localhost settings.

The app checks the verified Google email and only permits accounts listed in `[hireflow_access].allowed_emails`. Adding an email to the list grants workspace access; protect this file accordingly.

## 5. Google Calendar (optional)

Calendar scheduling requires separate Google Calendar Desktop OAuth setup. Follow `docs/GOOGLE_CALENDAR.md`. Calendar events are created only after a recruiter explicitly approves a booking. The event contains logistics, not resume content or screening notes. Google event creation does not prove that an invitation email was delivered or accepted.

## 6. Run the app

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The local Streamlit configuration binds to `127.0.0.1`. Use a browser on the same machine. Do not expose this development server to the public internet.

## 7. Recommended workflow

1. Sign in with an allow-listed Google recruiter account.
2. Create a job draft using **Create job** or the **Hiring Assistant**.
3. Review the generated job description and save it as a Draft.
4. Upload candidate PDF/DOCX resumes through **Applications**.
5. Inspect extracted source text and warnings before authorizing AI screening.
6. Review each criterion assessment and supporting source quote. Re-evaluate after job requirements change.
7. Record human review decisions; do not use model output as a sole hiring decision.
8. Prepare interview questions, then use **Scheduling** for a separately reviewed calendar proposal when configured.
9. Ask the **MCP Assistant** read-only questions about your own jobs or aggregate application processing counts.

## 8. Tests and checks

Run the complete test suite in the configured Windows environment:

```powershell
.\.venv\Scripts\python.exe -m compileall -q app.py hireflow tests
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Live Azure, Google sign-in, and Google Calendar integration checks require the relevant credentials and are not replaced by offline unit tests. Review `docs/VERIFICATION.md` and the current deployment assessment before making release decisions.

## 9. Project structure

```text
hireflow-ai/
  app.py
  check_azure.py
  hireflow/
    agents/          # JD, resume, matching, interview and scheduling agents
    core/            # Azure configuration and safe error handling
    repositories/    # SQLite persistence and recruiter ownership checks
    schemas/         # Pydantic request/response contracts
    services/        # Authentication, memory, screening, approval, MCP, calendar
    ui/              # Streamlit screens and theme
    workflows/       # LangGraph and deterministic workflows
    mcp_server.py    # Local read-only MCP server
  tests/
  docs/
  scripts/
  .env.example
  .streamlit/secrets.example.toml
```

Private local files such as `.env`, `.streamlit/secrets.toml`, `data/`, uploaded resumes, calendar tokens, and SQLite databases are intentionally excluded from source-control and release ZIPs.

## 10. Important boundaries and known limitations

- This is a local development/demo application, not a public production deployment. `docs/DEPLOYMENT_READINESS.md` lists the remaining requirements.
- SQLite and local document storage are used. There is no configured production database, private object store, durable worker queue, operational monitoring, or tested disaster-recovery process.
- Existing legacy jobs without an `owner_email` are preserved but are not automatically assigned to a recruiter. They will not appear in normal recruiter-scoped views until ownership is migrated deliberately.
- Jobs can be saved, updated and archived locally. External LinkedIn/Naukri publishing is not implemented; the app does not claim a job is externally published.
- A general Gmail/email sending service and external assessment invitation delivery are not implemented. Interview invitation text can be drafted; Google Calendar can request invitation delivery through event creation after explicit approval.
- Approval schema/repository/service are available, but not every consequential workflow is yet executed through one durable, one-time approval-token gate. The action executor's boolean approval flag is a foundation and must not be treated as an independently secure authorization token.
- Resume processing runs inside the Streamlit process. A crashed or interrupted workflow is restarted rather than resumed mid-step.
- Text-based PDF and DOCX extraction is bounded. OCR is not implemented. Inspect source previews and parser warnings; complex DOCX elements, images and scanned PDFs may not be extracted.
- Candidate availability is not queried. Organizer free/busy checks cannot be atomic with external calendar clients. Review uncertain bookings through the documented reconciliation flow.
- No automatic accept/reject, protected-trait inference, personality scoring, or final candidate ranking is performed.

Azure model usage may incur charges. Uploaded resumes are sent to the configured Azure resource only when the recruiter starts AI processing. SQLite contains original resume bytes and extracted text; protect the `data/` directory and backups.

## 11. Troubleshooting

- **Missing package:** install `requirements.txt` using the same `.venv` that starts Streamlit.
- **Google login configuration error:** check `.streamlit/secrets.toml`, OAuth redirect URI, and the recruiter allow-list.
- **Azure error:** run `check_azure.py` and verify endpoint, key and deployment names locally. Never share the key.
- **Embedding 404:** check that `AZURE_EMBEDDING_DEPLOYMENT` exists in the configured Azure resource.
- **Calendar error:** verify the separate Calendar OAuth setup in `docs/GOOGLE_CALENDAR.md`.
- **Port busy:** stop the existing Streamlit process with Ctrl+C, then restart the app.
- **Legacy job not visible:** review the ownership migration guidance; do not assign records to an account without confirming the intended owner.
