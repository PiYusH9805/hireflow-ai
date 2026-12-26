"""Read-only slot discovery followed by a separately approved calendar write."""
from datetime import datetime, timedelta
from hireflow.agents.scheduling_agent import suggest_slots, validate_window, overlaps
from hireflow.repositories import scheduling
from hireflow.schemas.resumes import WorkflowError
from hireflow.schemas.scheduling import UTC, email, instant
from hireflow.services.google_calendar import GoogleCalendar, CalendarWriteRejected
from hireflow.repositories.jobs import normalize_owner_email


def verify_calendar_owner(client, owner_email):
    """Never use another recruiter's locally connected Calendar account."""
    if owner_email is not None and client.account != normalize_owner_email(owner_email):
        raise WorkflowError('The connected Google Calendar account does not match the signed-in recruiter. Connect your own account.')


def find_slots(plan_id, candidate_email, first_day, days, work_start, work_end,
               timezone_name, weekdays, calendar=None, now=None, *, owner_email=None):
    now = instant(now or datetime.now(UTC))
    plan = (
        scheduling.get_plan_for_owner(plan_id, owner_email)
        if owner_email else scheduling.get_plan(plan_id)
    )  # Verify ownership before any external request.
    candidate = email(candidate_email)
    start, end = validate_window(first_day, days, work_start, work_end, timezone_name, weekdays, now)
    client = calendar or GoogleCalendar()
    try:
        verify_calendar_owner(client, owner_email)
        if candidate == client.account:
            raise WorkflowError('The candidate address must differ from the organizer account.')
        busy = client.busy(start - timedelta(minutes=15), end + timedelta(minutes=15))
        busy += scheduling.reserved_intervals(client.account)
        slots = suggest_slots(first_day,days,work_start,work_end,timezone_name,weekdays,
                              plan['logistics']['duration'],busy,now)
        return scheduling.add_proposals(plan_id,client.account,candidate,slots)
    finally:
        if calendar is None:
            client.close()


def validate_event(proposal, event):
    """Only the event belonging to this exact approved proposal proves success."""
    try:
        valid = (event['id'] == proposal['id'] and event.get('status') != 'cancelled'
            and event['extendedProperties']['private']['hireflowProposal'] == proposal['id']
            and instant(event['start']['dateTime']) == instant(proposal['start_utc'])
            and instant(event['end']['dateTime']) == instant(proposal['end_utc'])
            and proposal['candidate_email'] in {a.get('email','').lower() for a in event.get('attendees',[])})
    except (KeyError, TypeError, WorkflowError):
        valid = False
    if not valid:
        raise WorkflowError('The Google event does not match this proposal. Review the calendar manually; no second invitation will be sent.')
    return event


def book_slot(key, approved=False, calendar=None, now=None, *, owner_email=None):
    if approved is not True:
        raise WorkflowError('Explicitly approve the recipient, time and event before sending an invitation.')
    proposal = (
        scheduling.get_proposal_for_owner(key, owner_email)
        if owner_email else scheduling.get_proposal(key)
    )
    if proposal['status'] == 'Booked':
        return proposal['event']
    if proposal['status'] != 'Draft':
        raise WorkflowError('A booking was already attempted. Use Check booking outcome.')
    scheduling.get_plan(proposal['plan_id'])
    client = calendar or GoogleCalendar()
    try:
        verify_calendar_owner(client, owner_email)
        if client.account != proposal['organizer']:
            raise WorkflowError('Reconnect the Google account used for this proposal.')
        start, end = instant(proposal['start_utc']), instant(proposal['end_utc'])
        busy = client.busy(start-timedelta(minutes=15),end+timedelta(minutes=15))
        if overlaps(start,end,busy):
            raise WorkflowError('This slot is no longer free. Find new slots.')
        scheduling.reserve(key,client.account,now)
        try:
            event = validate_event(proposal,client.insert_event(proposal['payload']))
            scheduling.mark_booked(key,event)
            return event
        except CalendarWriteRejected:
            scheduling.release_rejected(key)
            raise
        except Exception:
            scheduling.mark_uncertain(key)
            raise WorkflowError('Booking outcome is unresolved. Use Check booking outcome. Do not send another invitation.') from None
    finally:
        if calendar is None:
            client.close()


def reconcile_booking(key, calendar=None, *, owner_email=None):
    proposal = (
        scheduling.get_proposal_for_owner(key, owner_email)
        if owner_email else scheduling.get_proposal(key)
    )
    if proposal['status'] == 'Draft':
        raise WorkflowError('No booking has been attempted for this proposal.')
    client = calendar or GoogleCalendar()
    try:
        verify_calendar_owner(client, owner_email)
        if client.account != proposal['organizer']:
            raise WorkflowError('Reconnect the original organizer account.')
        event = client.get_event(key)
        if event is None:
            raise WorkflowError('The event is not confirmed in Google yet. No invitation was resent. Inspect Google Calendar before resolving this booking.')
        validate_event(proposal,event)
        scheduling.mark_booked(key,event)
        return event
    finally:
        if calendar is None:
            client.close()
