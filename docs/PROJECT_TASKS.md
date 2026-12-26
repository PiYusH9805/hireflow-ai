# HireFlow AI implementation checklist

This checklist distinguishes working code from independently verified live integrations.

## Existing project baseline
- [x] Recruiter-owned job records, applications and evidence-based screening workflows.
- [x] MCP read-only job and application tools, assistant routing and review screens.
- [x] Interview preparation and Google Calendar scheduling code with human approval.
- [x] Local application-review alerts, offer-letter scaffolding and onboarding checklist drafts.
- [ ] Live Azure, Google sign-in, transcription and Calendar end-to-end verification with the owner's configured services.

## Priorities
- [x] Route explicit local hiring report, application review, offer draft and onboarding checklist requests without an Azure model call; preserve negation and external-action routing.
- [x] Add selected Hinglish report, offer, onboarding and seven-day review phrases, and avoid local shortcuts for combined/negated requests.
- [ ] Improve broader English/Hinglish intent handling and verify live Azure routing.
- [x] Make deterministic recruiter-email drafts ask for clarification on ambiguous or negated outcomes.
- [x] Clear in-memory app state when the authenticated recruiter changes; test identity changes.
- [ ] Continue verifying owner isolation and action approvals across every workflow.
- [x] Add interview-to-scheduling handoff for the approved candidate and draft; verify locally with synthetic applications. Live Calendar integration remains unverified.
- [x] Add local explicitly approved single-message Gmail delivery with separate OAuth, owner checks and conservative one-attempt handling.
- [ ] Verify Gmail OAuth and a controlled end-to-end send with the owner's account; no live send has been tested.
- [x] Add durable local monitoring snapshots, a dashboard review panel and an on-demand check; distinguish draft creation from publication.
- [x] Open the correct owned job from a monitoring alert for manual review and editing.
- [x] Add AI-assisted description suggestions for owned drafts with review, explicit save and revision checks; live Azure verification remains pending.
- [ ] Configure and independently verify scheduled monitoring on the owner’s machine; external job-board publication is not yet integrated.
- [ ] Add supported job-board integration only after platform API access and publishing permissions are available.
- [x] Add locally prepared offer previews, explicit review and email handoff, plus a downloadable onboarding checklist.
- [ ] Add approved procurement integration and further onboarding workflows; no orders are placed yet.
- [x] Connect reviewed voice transcription to MCP Assistant using the existing Azure transcription service.
- [ ] Verify live microphone transcription with a configured Azure speech deployment; spoken replies and real-time voice remain future work.
- [x] Add job-wise application and processing counts to the owner-scoped hiring report.
- [ ] Extend reports and document actual measurements and limitations.
- [ ] Update setup, run and demo instructions. Run automated regressions and record remaining gaps.

## Latest verification
- The automated suite passed 285 tests. These checks include mocked integrations and local SQLite, not proof of live email delivery or external API access.
- Local assistant integration tests verify that report and monitoring results are scoped to the signed-in recruiter.

The project remains a local development application. Do not claim external posting, delivery, scheduling or purchasing has succeeded without verification from the corresponding service.
