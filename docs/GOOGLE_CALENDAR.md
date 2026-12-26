# Google Calendar setup and Scheduling Agent

This is a local, single-user integration. It reads the signed-in recruiter's calendar,
then creates an interview event and requests a candidate invitation only when the
recruiter approves the exact saved recipient, time and event preview in Scheduling.
Azure credentials do not authorize Google. You do not need a Gmail password or app password.

## One-time setup

1. In https://console.cloud.google.com create or select a project.
2. Enable **Google Calendar API** for that project.
3. Open **Google Auth Platform** and configure app branding, audience and contact email.
   For a personal Gmail account, use External. While testing, add your own Google
   account as a test user. Testing-mode authorizations may expire and require reconnecting.
4. Create an OAuth client of type **Desktop app**. Download its JSON file.
   Save it as `data/google_oauth_client.json` inside HireFlow. Do not commit or share it.
5. In the project VS Code terminal run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe connect_google_calendar.py --account YOUR_GMAIL_ADDRESS
```

Use the recruiter Gmail address in place of YOUR_GMAIL_ADDRESS. Complete Google consent
in the browser. The script checks that the signed-in email matches the requested account.
A loopback callback listens on a temporary localhost port for up to two minutes.
If your browser does not open, run again in a normal interactive desktop terminal.

Scopes: calendar.events, calendar.freebusy, userinfo.email and openid. These allow calendar
availability checks, event creation and account identity verification. **Gmail inbox access
and a general Gmail send scope are not requested.** Calendar handles event invitations.
Tokens are saved in `data/google_calendar_token.json`, already excluded by the project's
`data/` Git ignore rule. Protect the local Windows account and data folder. To revoke access,
use Google account third-party access settings and remove the local token file.

## Using the agent

1. Applications: review a current evaluation and save **Shortlist for interview**.
2. Interviews: generate a preparation draft, review it and approve preparation.
3. Scheduling: enter the verified candidate email, dates, working hours and IANA timezone.
4. Find available slots. This only reads free/busy data and saves local proposals.
5. Review organizer, candidate address, selected time, subject and meeting details.
   The selected slot replaces the old free-text time from the preparation draft.
6. Check the explicit approval box and click **Approve and send calendar invitation**.

No resume, questions or screening feedback is included in the Google event. Meeting
details come from the approved preparation draft; an actual Google Meet link is not
automatically generated. Use your existing meeting link or a physical location.

The planner uses the approved duration, 15-minute increments, 15-minute busy-event
buffers and two hours notice. It rejects invalid ranges and skips ambiguous/nonexistent
DST start times. Candidate availability is unknown until the candidate responds.
An organizer popup reminder is requested 30 minutes before the event; this is not a
background email reminder service and delivery is not guaranteed.

## Reliability and current limits

The app rechecks calendar availability and current job/shortlist approval before writing.
A transaction reserves one active booking per application and prevents local organizer
overlaps. A stable event ID is stored before the request. If the response is lost,
**Check booking outcome** reads that ID; it never sends a second invitation. An unresolved
write blocks further bookings for that application. Inspect Google Calendar before any
manual resolution; do not reset the database or blindly resend.

Only the connected organizer calendar is checked. Google free/busy and event creation
are not an atomic reservation: an outside calendar client can create a conflict between
those requests. This is a local prototype, not a multi-user scheduling service.
Rescheduling/cancellation and release of unresolved local reservations are not automated.
Changes in Google are not continuously synchronized; Check booking outcome refreshes
the saved event where it still matches the proposal. Google event creation does not prove
email delivery or candidate acceptance. No external booking has been performed merely
by installing this update.

References checked 15 October 2026:
- https://developers.google.com/identity/protocols/oauth2/native-app
- https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query
- https://developers.google.com/workspace/calendar/api/v3/reference/events/insert
- https://docs.python.org/3/library/zoneinfo.html
