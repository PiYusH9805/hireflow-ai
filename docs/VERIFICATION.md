# Verification — v0.3.0

Verified on 13 October 2026 in the installed project at D:\PythonProject1\hireflow-ai.

## Completed checks

- Installed-project virtual environment: all 20 unittest tests passed (17.593 seconds).
- pip check: no broken requirements.
- Tests cover saved jobs, validation, stale edits, approval before save, agent refusals,
  source citations, one bounded citation repair attempt, upload deduplication, DOCX
  tables, invalid/empty/oversized files, candidate-local retrieval, processing leases,
  evaluation versions, failed runs, human reviews and Streamlit screens.
- Live Azure test with synthetic content: JD draft validated, Resume Agent output
  validated, text-embedding-3-small retrieval completed, Matching Agent covered both
  test criteria with valid source quotes, and the LangGraph workflow persisted results.
  No real applicant resume was used in this live test.
- Actual local Streamlit Overview was inspected in a browser; navigation, cards and
  existing job count rendered correctly.
- Upgrade preserved the existing one job and the original .env file unchanged.
  Previous source and database were backed up under .backups before installation.

## Issues found during verification

An initial live response combined noncontiguous source words into a quote. Validation
rejected it. Agent prompts now include contiguous-quote examples, with one bounded
repair attempt; a second invalid response still fails without saving an evaluation.

One earlier UI test run timed out during startup. The isolated workflow suite and the
final complete 20-test suite passed afterwards; browser startup also succeeded.

## What these checks do not establish

This is a functional check, not a recruitment accuracy, fairness, load, security or
production-readiness benchmark. Exact quote validation does not prove the model's
interpretation. Review source passages and make hiring decisions yourself. Real-world
resume evaluation, OCR, production authentication, persistent background workers,
publishing, email, interviews and procurement remain future work. See README.md and
ARCHITECTURE.md for supported inputs and current limits.

## Voice input update

All 23 offline tests passed after adding voice input, including malformed/oversized
recordings, missing deployment, exact speech deployment routing, empty transcripts,
editable transcript review and exactly-once chat submission across reruns.
Live microphone transcription has NOT been verified: a speech-to-text deployment
must first be configured. Existing .env was not modified by the voice update.

## Citation formatting fix (14 October 2026)

Citation validation now tolerates only whitespace differences (PDF line wraps, tabs,
repeated spaces) and restores the original source substring before saving. Changes to
words, numbers, punctuation or source IDs are still rejected. One bounded repair now
receives the failed structured output and validation location. Empty-page warnings
now distinguish absent page content from pages needing visual inspection.

The reported application's stored extracted text was rechecked locally and unchanged;
its warning was refreshed after a database backup. The failed model output was not
stored, so the exact original citation failure cannot be reconstructed. No live Azure
rerun of the user's resume was performed during this fix.

Targeted citation regression tests: 3/3 passed. Eight workflow backend checks also
passed before the Streamlit UI check stalled. The full suite was interrupted during a
UI check; this update does not claim a complete regression-suite pass.

## Source-reference pipeline

Following a live reproduction of PDF non-breaking spaces being emitted as NUL in
model quotations, agents now select source-line IDs. Python resolves IDs to exact
original quotations. The response schema enumerates allowed IDs for this resume;
unknown IDs and unsupported evidence still fail validation. The original document
and extracted text are unchanged. The Applications page clears old errors while a
new run is processing. Restart Streamlit completely after this update to reload
imported agent modules.

Live verification: application #2 completed with Ready for review and evaluation #1
saved. All saved profile and matching citations were revalidated locally against the
original extracted source. 24 backend tests passed; after adding the allowed-ID schema,
all three source-reference tests passed, including schema rejection of unknown IDs.
Full browser/UI regression was not repeated during this update.

## Interview preparation (v0.4)

Added Interview Planning Agent, interview schemas, SQLite plan/approval storage,
workflow and Interviews page. The existing text model is used by default. Human
shortlisting of the latest current evaluation is required before generation. The
same condition and review ID are rechecked transactionally before saving or approving.
No real applicant was shortlisted by the assistant. Calendar/email/reminders remain
unconnected; this agent prepares drafts only. Logistics are user-entered free text.

Five new backend tests passed for shortlist authorization, persistence and separate
approval, review changes before approval/during generation, and invalid evidence,
criteria and timing. Python compilation passed. The Streamlit UI automation stalled
and was interrupted; no live Azure interview-generation verification was performed.

## Scheduling update v0.5

Added a deterministic Scheduling Agent, Google Calendar adapter, Desktop OAuth sign-in
script, immutable slot proposals, explicit event/invitation approval and booking recovery.
The agent does not use an LLM for dates or calendar conflict decisions.

Verified 15 October 2026 in a staged copy: 42 backend checks passed, including 12 new
scheduling backend tests. Both new Streamlit scheduling UI tests passed (empty state,
explicit approval and no duplicate event on rerun). pip check reported no broken
requirements. Tests use temporary databases and fake Google responses.

No live Google account authorization, free/busy read, event insertion, invitation delivery
or candidate acceptance has been verified. Desktop OAuth client setup and user sign-in
are required. No live resume processing or candidate communication was performed.

Installed-project final verification: all 51 tests passed in 23.297 seconds on
15 October 2026, including existing UI flows and three scheduling/dashboard UI checks.
An earlier run exposed a Windows Application Control block on a NumPy DLL when the
Overview used a dataframe. The small recent-applications and deployment displays now
use ordinary Streamlit widgets; the final run had no app exception from those screens.
SQLite integrity_check returned ok. Existing counts were preserved: one job, two
applications, two evaluations, zero reviews and zero interview plans. The new scheduling
table starts empty. Existing .env was unchanged. Backup: .backups/v050-20261015-185841.
Google API responses in these tests were simulated; live OAuth and calendar verification
still require the user's Desktop OAuth client and sign-in.
