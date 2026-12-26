# Architecture and development checkpoints

## Layer responsibilities

Streamlit calls application services. Agents produce structured values. Repositories
own persistence and recruiter ownership checks. The assistant workflow routes natural-language
requests to bounded operations. The separate MCP assistant exposes only read-only job and
aggregate application tools, with the authenticated recruiter identity captured by the host.
The model has no direct SQL tool and cannot select a different recruiter's identity.

```mermaid
flowchart TD
  Auth[Google OIDC + recruiter allow-list] --> UI[Streamlit UI]
  UI --> JD[JD Agent]
  JD --> Approval[Explicit save approval]
  Approval --> Jobs[(Recruiter-owned jobs)]
  UI --> Upload[Local document extraction]
  Upload --> Apps[(Applications and original documents)]
  Apps --> Graph[LangGraph screening]
  Graph --> Parser[Resume Agent]
  Parser --> Retrieval[BM25 + Azure embeddings + RRF]
  Retrieval --> Matcher[Matching Agent]
  Matcher --> Validation[Schema and source-quote validation]
  Validation --> Results[(Versioned evaluations)]
  Results --> Review[Human review]
  Review --> Reviews[(Review history)]
```

## Evidence and context

Source IDs represent PDF pages or DOCX body blocks. Paragraph-aware chunking preserves
source IDs; oversized paragraphs are split near word boundaries with overlap. Top evidence
chunks prioritize context. Full source blocks also go to the matching agent, within a fixed
document limit, so a top-k retrieval omission is not treated as proof a qualification is absent.
Only one application's source blocks enter retrieval. Query rankings are not hiring scores.

No transformer is trained or modified here. Hosted Azure models provide inference. Their
internal architecture and behavior are not under this application's control. Model quality,
retrieval recall, fairness and consistency still require representative dataset evaluation.

## Persistence and concurrency

- Existing jobs schema remains compatible; new tables are added without dropping jobs.
- Application duplicates are keyed by job ID and SHA-256 content hash.
- Original bytes, text and extraction warnings are saved atomically in SQLite.
- A job snapshot/revision is stored with every successful evaluation.
- A run lease blocks duplicate processing while an attempt is active.
- Failures have sanitized messages and can be retried. Previous evaluations remain intact.
- Human reviews refer to an evaluation version and cannot use a stale job revision.

SQLite stores workflow runs/results. LangGraph itself is not configured as a durable
checkpoint engine in this release; an interrupted run restarts rather than resuming mid-node.

## Model configuration

`AZURE_OPENAI_DEPLOYMENT` is the fallback chat deployment. Optional overrides:

- `AZURE_JD_DEPLOYMENT`
- `AZURE_PARSER_DEPLOYMENT`
- `AZURE_MATCHER_DEPLOYMENT`
- `AZURE_EMBEDDING_DEPLOYMENT` (default `text-embedding-3-small`)

All must belong to the configured endpoint. Three compatible chat models are not assumed.
The current deployment inventory establishes gpt-4.1-mini and text-embedding-3-small as
the relevant pair. sora-2 and gpt-image-1-mini are excluded from screening.

## Checkpoints

- [x] Job drafts and JD assistant
- [x] Professional package structure and Streamlit screens
- [x] Resume upload and bounded text extraction
- [x] Full-document Resume Agent with quote validation
- [x] Hybrid evidence retrieval with Azure embeddings
- [x] Matching Agent and criterion coverage checks
- [x] Versioned results and human review
- [ ] Representative labeled dataset and measured quality comparison
- [x] Google OIDC recruiter sign-in and job/application ownership checks for workspace operations
- [x] Interview question preparation and recruiter-approved Google Calendar event workflow
- [x] Read-only recruiter-scoped MCP assistant
- [ ] Wire approval records into every consequential workflow with expiry, immutable payload binding and one-time execution
- [ ] Durable background workers, production database/object storage, monitoring and recovery
- [ ] Authorized job-platform publishing and seven-day monitoring
- [ ] General email / assessment delivery, approved offers, onboarding and procurement

## Verified documentation references

- https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/embeddings
- https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs
- https://docs.langchain.com/oss/python/langgraph/graph-api
- https://pypdf.readthedocs.io/en/stable/modules/PdfReader.html
- https://python-docx.readthedocs.io/en/latest/user/tables.html

## Authentication, recruiter ownership and assistant boundaries

Google OIDC identity is checked by the authentication service against a configured exact-email
allow-list. The application passes that verified email into job, application, interview and
scheduling access paths. Legacy jobs retain a null owner until explicitly migrated; they are not
automatically assigned. The local MCP child process receives the verified owner from its host,
and tool schemas do not accept an arbitrary owner argument. Its exposed tools are read-only.

Approval request schema, repository and service are implemented with owner-scoped retrieval and
decisions. These records are not yet the universal execution gate for every UI action. The
ActionExecutor's `approval_granted` boolean is not a secure approval credential by itself and
must not be exposed as a public authorization interface.

## Scheduling Agent v0.5

After approving an interview preparation draft, Scheduling checks the connected Google
organizer calendar. Deterministic planning applies working days, an IANA timezone,
15-minute increments, a 15-minute busy buffer and two hours notice. The UI presents
immutable proposals; a distinct approval allows the workflow to recheck currentness,
read fresh free/busy data, reserve a booking transactionally and call Google events.insert.

The new schedule_proposals table links application_id and plan_id with foreign keys.
A partial unique index permits one Booking, Booked or Uncertain record per application.
Local reservations also prevent overlapping organizer bookings from this app. A stable
Google event ID permits read-only reconciliation after an ambiguous write outcome.
Explicit HTTP rejections release the local attempt for new human approval; ambiguous
network/server failures remain Uncertain until the exact event is verified.

Google free/busy and insertion are not atomic with external calendar clients. Candidate
availability is not checked. OAuth tokens live in the ignored private data directory.
Calendar invitations are requested only on explicit approval; no general Gmail send
capability, automated rescheduling/cancellation or background reminder worker is added.
See GOOGLE_CALENDAR.md for setup and recovery limitations.
