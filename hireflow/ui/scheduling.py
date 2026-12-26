"""Google Calendar scheduling with an explicit preview before any invitation."""
from datetime import datetime, time
from urllib.parse import urlparse
import streamlit as st
from hireflow.repositories import applications, interviews, scheduling, jobs
from hireflow.services.google_calendar import account_status
from hireflow.schemas.scheduling import UTC, instant, zone
from hireflow.workflows.scheduling import find_slots, book_slot, reconcile_booking
from hireflow.core.azure import safe_error


def slot_label(row):
    tz = zone(row['timezone'])
    start, end = instant(row['start_utc']).astimezone(tz), instant(row['end_utc']).astimezone(tz)
    return f"{start:%a %d %b %Y, %H:%M} – {end:%H:%M} ({row['timezone']})"


def scheduling_page(owner_email=None):
    st.title('Interview scheduling')
    st.write('Find time in your Google Calendar, review the invitation, then approve booking.')
    account = account_status()
    if account:
        st.success(f'Google account: {account}')
    else:
        st.info('Connect your Google Calendar once from the VS Code terminal. Open docs/GOOGLE_CALENDAR.md for the setup steps.')
        st.code('.\\.venv\\Scripts\\python.exe connect_google_calendar.py --account YOUR_GMAIL_ADDRESS',language='powershell')
    st.caption('Only the connected organizer calendar is checked. Candidate availability is not known until they respond. Meeting invitations contain logistics, not screening results or resume evidence.')
    if owner_email:
        owned_jobs = jobs.list_jobs_for_owner(owner_email)
        apps = applications.list_applications_for_jobs(
            [job['id'] for job in owned_jobs]
        )
    else:
        # Used only by isolated legacy UI tests.
        apps = applications.list_applications()
    requested_plan_id = st.session_state.pop('handoff_plan_id', None)
    if not apps:
        st.info('Upload a resume, save a human shortlist and approve an interview preparation draft first.')
        return
    labels = {a['id']:f"#{a['id']} · {a['filename']} · {a['title']}" for a in apps}
    requested_id = st.session_state.pop('handoff_application_id', None)
    if requested_id is not None and requested_id not in labels:
        st.warning('The requested application was not found in your workspace. Select an application from the list.')
    options = list(labels)
    if requested_id in labels:
        st.session_state['scheduling_application_selection'] = requested_id
    elif st.session_state.get('scheduling_application_selection') not in labels:
        st.session_state['scheduling_application_selection'] = options[0]
    app_id = st.selectbox('Application to schedule',options,format_func=labels.get,key='scheduling_application_selection')
    evaluations = applications.list_evaluations(app_id)
    plans = []
    if evaluations:
        available_plans = (
            interviews.list_plans_for_owner(evaluations[0]['id'], owner_email)
            if owner_email else interviews.list_plans(evaluations[0]['id'])
        )
        for p in available_plans:
            try:
                if owner_email:
                    scheduling.get_plan_for_owner(p['id'], owner_email)
                else:
                    scheduling.get_plan(p['id'])
                plans.append(p)
            except Exception:
                pass
    if not plans:
        st.info('No approved current preparation draft. Finish the Interviews page first.')
    else:
        plan_map = {p['id']:p for p in plans}
        plan_ids = list(plan_map)
        if requested_plan_id is not None and requested_plan_id not in plan_map:
            st.warning('The requested preparation is unavailable or no longer current. Select an approved draft.')
        selected_index = plan_ids.index(requested_plan_id) if requested_plan_id in plan_map else 0
        with st.form(f'slot_search_{app_id}'):
            plan_id = st.selectbox('Approved preparation',plan_ids,index=selected_index,format_func=lambda n:f"Draft #{n} · {plan_map[n]['logistics_json']['duration']} minutes")
            candidate = st.text_input('Candidate email',max_chars=254,help='Enter and verify the candidate address. It is not guessed from the resume.')
            tz_name = st.text_input('Timezone',value='Asia/Kolkata',help='IANA name, for example Asia/Kolkata or Europe/London.')
            cols = st.columns(2)
            first_day = cols[0].date_input('Search from',value=datetime.now(zone('Asia/Kolkata')).date())
            days = cols[1].number_input('Days to search',min_value=1,max_value=14,value=7)
            cols = st.columns(2)
            start = cols[0].time_input('Working day starts',value=time(9))
            end = cols[1].time_input('Working day ends',value=time(18))
            weekday_names = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
            selected = st.multiselect('Working days',weekday_names,default=weekday_names[:5])
            submitted = st.form_submit_button('Find available slots',disabled=not account)
        st.caption('Suggestions use a 15-minute grid, a 15-minute gap around busy events and at least two hours notice. Finding slots sends no invitation.')
        if submitted:
            try:
                with st.spinner('Reading calendar availability…'):
                    ids = find_slots(
                        plan_id, candidate, first_day, int(days), start, end, tz_name,
                        [weekday_names.index(x) for x in selected],
                        owner_email=owner_email,
                    )
                if ids:
                    st.success(f'{len(ids)} proposals saved. Review a slot below.')
                else:
                    st.info('No matching free slots. Try another date range or working hours.')
            except Exception as error:
                st.error(safe_error(error))
    rows = (
        scheduling.list_proposals_for_owner(app_id, owner_email)
        if owner_email else scheduling.list_proposals(app_id)
    )
    if not rows:
        return
    st.subheader('Saved scheduling proposals')
    for row in rows[:30]:
        key = row['id']
        with st.expander(f"{slot_label(row)} · {row['status']}",expanded=row['status']!='Draft'):
            proposal = (
                scheduling.get_proposal_for_owner(key, owner_email)
                if owner_email else scheduling.get_proposal(key)
            )
            payload = proposal['payload']
            st.write(f"Organizer: {row['organizer']}")
            st.write(f"Candidate: {row['candidate_email']}")
            st.write(f"Subject: {payload['summary']}")
            st.text('Location / meeting details: '+payload['location'])
            st.text(payload['description'])
            st.caption('The selected slot replaces the earlier free-text proposed time in the preparation draft. A Google Calendar popup reminder is requested 30 minutes before the event; this is not a separate email-reminder service.')
            try:
                scheduling.get_plan(row['plan_id'])
                current = True
            except Exception:
                current = False
                st.warning('The underlying job or shortlist changed. No new booking is allowed. An existing Google event is not automatically cancelled.')
            if row['status']=='Draft':
                approved = st.checkbox('I verified this recipient and slot. Create this event and send the Google Calendar invitation.',key=f'approve_slot_{key}')
                if st.button('Approve and send calendar invitation',key=f'book_{key}',disabled=not account or not current or not approved):
                    try:
                        with st.spinner('Rechecking availability and creating the event…'):
                            book_slot(key,approved=True,owner_email=owner_email)
                        st.rerun()
                    except Exception as error:
                        st.error(safe_error(error))
            else:
                if row['status']=='Booked':
                    st.success('Google event recorded. Invitation sending was requested; delivery and candidate acceptance are not confirmed.')
                    link = (proposal['event'] or {}).get('htmlLink','')
                    if urlparse(link).scheme=='https' and urlparse(link).hostname=='www.google.com':
                        st.link_button('Open Google Calendar event',link)
                else:
                    st.warning('A booking was attempted but its outcome is unresolved. Check its outcome before doing anything else.')
                if st.button('Check booking outcome',key=f'check_{key}',disabled=not account):
                    try:
                        reconcile_booking(key,owner_email=owner_email)
                        st.rerun()
                    except Exception as error:
                        st.error(safe_error(error))
    st.caption('Rescheduling and cancellation are currently managed in Google Calendar. HireFlow keeps the original booking record; it does not automatically release or send a second booking for this application.')
