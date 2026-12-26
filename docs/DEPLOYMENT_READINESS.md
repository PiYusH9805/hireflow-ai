
# HireFlow AI — Deployment Readiness Assessment

**Project:** AI-Powered Agentic Recruitment & Hiring Automation

**Phase:** Phase 10 — Deployment and Documentation

**Assessment Date:** 21 December 2026

**Current Status:** Local development application; not production-ready.

---

## 1. Current Application Architecture

The current HireFlow AI implementation uses:

- Python
- Streamlit
- LangGraph
- Azure OpenAI
- Pydantic
- SQLite
- PDF and DOCX document processing
- Google Calendar integration

The application currently runs through:

```powershell
python -m streamlit run app.py
```

The application includes Google OIDC sign-in with a configured recruiter email allow-list,
plus recruiter-scoped access for the main jobs, applications, interviews and scheduling workflows.
It remains a local development application; the current setup is not an audited production tenant
architecture.

## 2. Current Configuration

### Environment variables

Azure configuration is managed through environment variables.

The project provides:

- AZURE_OPENAI_API_KEY
- AZURE_OPENAI_ENDPOINT
- AZURE_OPENAI_DEPLOYMENT
- AZURE_EMBEDDING_DEPLOYMENT
- AZURE_TRANSCRIPTION_DEPLOYMENT

Optional model-specific overrides are documented in `.env.example`.

### Git security

The existing `.gitignore` excludes:

- `.env`
- `.env.*`
- `.venv/`
- `data/`
- `.backups/`
- `.streamlit/secrets.toml`

The actual `.env` file must remain private.

Never commit API keys, OAuth tokens, database files or uploaded resumes.

### Streamlit configuration

The current `.streamlit/config.toml` configures local development.

It uses:

```toml
[server]
address = "127.0.0.1"
```

Production hosting configuration must be selected according to the chosen hosting platform.

Do not change the local configuration blindly.

## 3. Current Deployment Limitations

The current application has the following limitations:

1. Google OIDC and exact-email allow-list checks are implemented, but production identity lifecycle, administrator controls and session policy still need review.
2. Main workspace records are scoped to the authenticated recruiter; legacy records with no owner are not automatically assigned.
3. Cross-tenant isolation requires a broader security review and adversarial integration testing before production use.
4. SQLite is used for local persistence.
5. Original resumes and extracted text are stored locally.
6. Document parsing runs in the application process.
7. Background processing is not configured with a durable worker.
8. Production monitoring and operational alerting are not configured.
9. Production backup and recovery procedures need to be established and tested.
10. Google Calendar OAuth requires separate configuration and reconciliation of uncertain external writes.
11. Approval request storage exists, but approval records are not yet the universal, one-time execution gate for all sensitive operations.
12. General email delivery, external assessments and job-board publishing are not implemented.

These limitations must be reviewed before exposing the application publicly.

## 4. Production Readiness Requirements

### Authentication and access control

- Implement secure recruiter authentication.
- Protect sensitive pages and actions.
- Enforce appropriate authorization.
- Prevent unauthorized access to resumes and candidate evaluations.
- Define session and logout behaviour.

### Database and document storage

- Decide whether SQLite is sufficient for the intended deployment.
- Evaluate PostgreSQL if multi-user or concurrent production access is required.
- Use persistent private storage for uploaded documents.
- Define backup and restoration procedures.
- Define document retention and deletion policies.

### Secrets management

- Keep Azure API keys on the server side.
- Use deployment-platform secrets or an appropriate secret manager.
- Never expose credentials in frontend code.
- Never print keys or authorization headers in logs.
- Rotate any credential that may have been exposed.

### Processing reliability

- Configure appropriate request timeouts.
- Handle Azure rate limits and transient failures.
- Prevent duplicate processing.
- Evaluate durable background processing for lengthy workflows.
- Preserve human approval before consequential recruitment actions.

### Privacy and security

- Restrict access to original resumes.
- Avoid unnecessary candidate information in logs.
- Protect database backups.
- Validate uploaded files.
- Review access permissions.
- Test recovery procedures.

### Monitoring

- Add operational error logging.
- Monitor application health.
- Track failed processing attempts.
- Monitor Azure model usage and costs.
- Avoid storing sensitive resume contents in diagnostic logs.

## 5. Deployment Platform Decision

The final hosting platform has not yet been selected.

Before selecting a platform, verify:

- Python and Streamlit compatibility.
- Secure environment-variable configuration.
- Persistent private storage.
- Database persistence.
- File upload limits.
- Network access to Azure.
- HTTPS support.
- Authentication and access control.
- Hosting cost and resource limits.

No public deployment should occur before the required security and privacy controls are implemented.

## 6. Pre-deployment Checklist

### Application

- [x] Application runs locally.
- [x] Existing automated tests pass.
- [x] Matching evaluation executed.
- [x] Resume parsing evaluation executed.
- [x] Google OIDC recruiter authentication implemented for local use.
- [x] Main workspace owner checks implemented.
- [ ] Production identity governance and authorization audit completed.
- [ ] Multi-user isolation reviewed with adversarial integration tests.
- [ ] Production storage configured.
- [ ] Backup and recovery tested.

### Configuration

- [x] `.env.example` exists.
- [x] `.env` is excluded by `.gitignore`.
- [x] Local security audit passed.
- [ ] Production secrets configured.
- [ ] Production server settings reviewed.
- [ ] Deployment environment verified.

### Operations

- [ ] Hosting platform selected.
- [ ] Monitoring configured.
- [ ] Production smoke tests completed.
- [ ] Rollback procedure documented.
- [ ] Data retention policy documented.

## 7. Deployment Decision

**Current decision: NOT READY FOR PUBLIC PRODUCTION DEPLOYMENT.**

The application is suitable for local development and controlled demonstration with synthetic or appropriately authorized data. Google sign-in does not, by itself, make the application production-ready. Complete the remaining approval enforcement, storage, background processing, monitoring, privacy and recovery controls before public deployment.

Public deployment should wait until authentication, authorization, data isolation, persistent storage and operational security requirements have been addressed.

---

## 8. Next Development Milestone

The next milestone is approval-gate integration and production hardening. Preserve the existing Streamlit application and recruitment workflows rather than replacing the technology stack without a clear requirement.
