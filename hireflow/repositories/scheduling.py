"""Persist immutable proposals and reserve one booking per application."""
import json
from uuid import uuid4
from datetime import datetime
from hireflow.repositories.jobs import connection, utc_now, normalize_owner_email
from hireflow.repositories.interviews import check_eligible
from hireflow.schemas.resumes import WorkflowError
from hireflow.schemas.scheduling import UTC, instant


def init_scheduling():
    with connection() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS schedule_proposals (
            id TEXT PRIMARY KEY,
            application_id INTEGER NOT NULL REFERENCES applications(id),
            plan_id INTEGER NOT NULL REFERENCES interview_plans(id),
            organizer TEXT NOT NULL, candidate_email TEXT NOT NULL,
            start_utc TEXT NOT NULL, end_utc TEXT NOT NULL, timezone TEXT NOT NULL,
            payload_json TEXT NOT NULL, created_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Draft'
                CHECK(status IN ('Draft','Booking','Booked','Uncertain')),
            approved_at TEXT, event_json TEXT, error TEXT
        );
        CREATE UNIQUE INDEX IF NOT EXISTS one_active_booking_per_application
        ON schedule_proposals(application_id) WHERE status IN ('Booking','Booked','Uncertain');
        ''')


def eligible_plan(db, plan_id):
    row = db.execute('SELECT * FROM interview_plans WHERE id=?', (plan_id,)).fetchone()
    if not row or not row['approved_at']:
        raise WorkflowError('Approve a current interview preparation draft first.')
    check_eligible(db, row['evaluation_id'], row['review_id'])
    job = db.execute('''SELECT j.title,e.application_id FROM evaluations e
        JOIN applications a ON a.id=e.application_id JOIN jobs j ON j.id=a.job_id WHERE e.id=?''', (row['evaluation_id'],)).fetchone()
    return {**dict(row), **dict(job), 'logistics': json.loads(row['logistics_json'])}


def get_plan(plan_id):
    with connection() as db:
        return eligible_plan(db, plan_id)


def add_proposals(plan_id, organizer, candidate, slots):
    ids = []
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        plan = eligible_plan(db, plan_id)
        active = db.execute("SELECT id FROM schedule_proposals WHERE application_id=? AND status!='Draft'", (plan['application_id'],)).fetchone()
        if active:
            raise WorkflowError('This application already has an active or unresolved booking. Check its outcome below.')
        for slot in slots:
            key = uuid4().hex  # Valid Google event ID alphabet; reused on recovery.
            payload = {'id': key, 'summary': f"Interview - {plan['title']}",
                'location': plan['logistics']['meeting_details'],
                'description': 'Interview invitation from the recruitment team. Please respond using your calendar. This invitation does not confirm candidate availability.',
                'start': {'dateTime': slot['start'], 'timeZone': slot['timezone']},
                'end': {'dateTime': slot['end'], 'timeZone': slot['timezone']},
                'attendees': [{'email': candidate}],
                'extendedProperties': {'private': {'hireflowProposal': key}},
                'reminders': {'useDefault': False, 'overrides': [{'method': 'popup', 'minutes': 30}]}}
            db.execute('''INSERT INTO schedule_proposals
                (id,application_id,plan_id,organizer,candidate_email,start_utc,end_utc,timezone,payload_json,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)''', (key,plan['application_id'],plan_id,organizer,candidate,
                slot['start'],slot['end'],slot['timezone'],json.dumps(payload),utc_now()))
            ids.append(key)
    return ids


def get_proposal(key):
    with connection() as db:
        row = db.execute('SELECT * FROM schedule_proposals WHERE id=?', (key,)).fetchone()
    if not row:
        raise WorkflowError('Scheduling proposal not found.')
    result = dict(row)
    result['payload'] = json.loads(result['payload_json'])
    result['event'] = json.loads(result['event_json']) if result['event_json'] else None
    return result


def list_proposals(application_id):
    with connection() as db:
        return [dict(r) for r in db.execute('SELECT * FROM schedule_proposals WHERE application_id=? ORDER BY created_at DESC,rowid DESC', (application_id,))]


def reserved_intervals(account):
    with connection() as db:
        return [dict(r) for r in db.execute("SELECT start_utc AS start,end_utc AS end FROM schedule_proposals WHERE organizer=? AND status!='Draft'",(account,))]


def release_rejected(key):
    with connection() as db:
        db.execute("UPDATE schedule_proposals SET status='Draft',approved_at=NULL,error=NULL WHERE id=? AND status='Booking'",(key,))


def reserve(key, account, now=None):
    now = instant(now or datetime.now(UTC))
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM schedule_proposals WHERE id=?', (key,)).fetchone()
        if not row or row['organizer'] != account:
            raise WorkflowError('Connect the Google account used to create this proposal.')
        if row['status'] != 'Draft':
            raise WorkflowError('This proposal was already attempted. Use Check booking outcome; do not send it again.')
        eligible_plan(db, row['plan_id'])
        if instant(row['start_utc']) <= now:
            raise WorkflowError('This proposed slot has passed. Find new slots.')
        if db.execute("SELECT id FROM schedule_proposals WHERE application_id=? AND status!='Draft'", (row['application_id'],)).fetchone():
            raise WorkflowError('Another booking already exists or has an unresolved outcome for this application.')
        from hireflow.agents.scheduling_agent import overlaps
        held = db.execute("SELECT start_utc AS start,end_utc AS end FROM schedule_proposals WHERE organizer=? AND status!='Draft'",
                          (account,)).fetchall()
        if overlaps(instant(row['start_utc']),instant(row['end_utc']),held):
            raise WorkflowError('Another HireFlow booking holds this slot. Find new slots.')
        db.execute("UPDATE schedule_proposals SET status='Booking',approved_at=?,error=NULL WHERE id=?", (utc_now(),key))


def mark_uncertain(key):
    with connection() as db:
        db.execute("UPDATE schedule_proposals SET status='Uncertain',error=? WHERE id=? AND status='Booking'",
            ('Google outcome is unresolved. Check booking outcome before any other action.',key))


def mark_booked(key, event):
    with connection() as db:
        db.execute("UPDATE schedule_proposals SET status='Booked',event_json=?,error=NULL WHERE id=? AND status IN ('Booking','Uncertain','Booked')",
                   (json.dumps(event),key))


# ------------------------------------------------------------
# Recruiter-scoped scheduling access
# ------------------------------------------------------------

def get_plan_for_owner(plan_id, owner_email):
    owner = normalize_owner_email(owner_email)
    with connection() as db:
        row = db.execute(
            """
            SELECT p.id
            FROM interview_plans p
            JOIN evaluations e ON e.id = p.evaluation_id
            JOIN applications a ON a.id = e.application_id
            JOIN jobs j ON j.id = a.job_id
            WHERE p.id = ? AND j.owner_email = ?
            """,
            (plan_id, owner),
        ).fetchone()
        if not row:
            raise WorkflowError("Interview preparation not found or access denied.")
        return eligible_plan(db, plan_id)


def list_proposals_for_owner(application_id, owner_email):
    owner = normalize_owner_email(owner_email)
    with connection() as db:
        rows = db.execute(
            """
            SELECT p.*
            FROM schedule_proposals p
            JOIN applications a ON a.id = p.application_id
            JOIN jobs j ON j.id = a.job_id
            WHERE p.application_id = ? AND j.owner_email = ?
            ORDER BY p.created_at DESC, p.rowid DESC
            """,
            (application_id, owner),
        ).fetchall()
    return [dict(row) for row in rows]


def get_proposal_for_owner(key, owner_email):
    owner = normalize_owner_email(owner_email)
    with connection() as db:
        row = db.execute(
            """
            SELECT p.*
            FROM schedule_proposals p
            JOIN applications a ON a.id = p.application_id
            JOIN jobs j ON j.id = a.job_id
            WHERE p.id = ? AND j.owner_email = ?
            """,
            (key, owner),
        ).fetchone()
    if not row:
        raise WorkflowError("Scheduling proposal not found or access denied.")
    result = dict(row)
    result["payload"] = json.loads(result["payload_json"])
    result["event"] = json.loads(result["event_json"]) if result["event_json"] else None
    return result
