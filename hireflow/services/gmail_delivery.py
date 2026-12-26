"""Explicitly approved Gmail delivery with a durable one-attempt outbox."""
import base64
import json
from email.message import EmailMessage
from uuid import uuid4

from hireflow.repositories import jobs
from hireflow.schemas.scheduling import email
from hireflow.schemas.resumes import WorkflowError

SCOPES = ['https://www.googleapis.com/auth/gmail.send',
          'https://www.googleapis.com/auth/userinfo.email', 'openid']


def token_path():
    return jobs.DATA_DIR / 'gmail_token.json'


def gmail_account():
    try:
        return email(json.loads(token_path().read_text(encoding='utf-8'))['account'])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def init_outbox():
    with jobs.connection() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS gmail_outbox (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, recipient TEXT NOT NULL,
            subject TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL,
            created_at TEXT NOT NULL, gmail_id TEXT,
            CHECK(status IN ('Draft','Sending','Sent','Uncertain'))
        )''')


def create_draft(owner, recipient, subject, body):
    owner = jobs.normalize_owner_email(owner)
    recipient = email(recipient)
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 200 or '\n' in subject or '\r' in subject:
        raise WorkflowError('Enter a single-line subject of up to 200 characters.')
    if not isinstance(body, str) or not body.strip() or len(body) > 15000:
        raise WorkflowError('Enter a message of up to 15,000 characters.')
    if '[' in subject or '[' in body:
        raise WorkflowError('Replace draft placeholders before saving the email.')
    init_outbox()
    key = uuid4().hex
    with jobs.connection() as db:
        db.execute('INSERT INTO gmail_outbox VALUES (?,?,?,?,?,?,?,?)',
                   (key, owner, recipient, subject.strip(), body.strip(), 'Draft', jobs.utc_now(), None))
    return key


def get_draft(key, owner):
    owner = jobs.normalize_owner_email(owner)
    init_outbox()
    with jobs.connection() as db:
        row = db.execute('SELECT * FROM gmail_outbox WHERE id=? AND owner=?', (key, owner)).fetchone()
    if not row:
        raise WorkflowError('Email draft not found or access denied.')
    return dict(row)


def list_outbox(owner, limit=25):
    owner = jobs.normalize_owner_email(owner)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Outbox limit must be between 1 and 100.')
    init_outbox()
    with jobs.connection() as db:
        rows = db.execute('SELECT id, recipient, subject, status, created_at FROM gmail_outbox WHERE owner=? ORDER BY created_at DESC, rowid DESC LIMIT ?', (owner, limit)).fetchall()
    return [dict(row) for row in rows]


def send_draft(key, owner, *, approved=False, sender=None):
    """Reserve once before network activity; any ambiguous failure blocks retries."""
    owner = jobs.normalize_owner_email(owner)
    if approved is not True:
        raise WorkflowError('Review and explicitly approve the email before sending.')
    record = get_draft(key, owner)
    if record['status'] != 'Draft':
        raise WorkflowError('This draft was already attempted. Check Gmail Sent before taking further action.')
    if sender is None:
        sender = GmailSender()
        close_sender = True
    else:
        close_sender = False
    try:
        if sender.account != owner:
            raise WorkflowError('Connect the Gmail account of the signed-in recruiter.')
        with jobs.connection() as db:
            changed = db.execute("UPDATE gmail_outbox SET status='Sending' WHERE id=? AND owner=? AND status='Draft'", (key, owner)).rowcount
            if changed != 1:
                raise WorkflowError('This draft has already been attempted.')
        message = EmailMessage()
        message['To'] = record['recipient']
        message['From'] = owner
        message['Subject'] = record['subject']
        message.set_content(record['body'])
        try:
            result = sender.send(message)
            if not isinstance(result, dict) or not isinstance(result.get('id'), str) or not result['id']:
                raise ValueError('Missing Gmail message ID')
            with jobs.connection() as db:
                db.execute("UPDATE gmail_outbox SET status='Sent',gmail_id=? WHERE id=? AND owner=? AND status='Sending'", (result['id'], key, owner))
            return result['id']
        except Exception:
            with jobs.connection() as db:
                db.execute("UPDATE gmail_outbox SET status='Uncertain' WHERE id=? AND owner=? AND status='Sending'", (key, owner))
            raise WorkflowError('Email outcome is uncertain. Check Gmail Sent before attempting another message.') from None
    finally:
        if close_sender:
            sender.close()


class GmailSender:
    def __init__(self):
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import AuthorizedSession
            data = json.loads(token_path().read_text(encoding='utf-8'))
            self.account = email(data['account'])
            credentials = Credentials.from_authorized_user_info(data['credentials'], SCOPES)
            self.session = AuthorizedSession(credentials)
        except (ImportError, OSError, ValueError, KeyError, TypeError):
            raise WorkflowError('Connect Gmail first. See docs/GMAIL_SETUP.md.') from None

    def send(self, message):
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode('ascii')
        response = self.session.post('https://gmail.googleapis.com/gmail/v1/users/me/messages/send', json={'raw': raw}, timeout=30)
        response.raise_for_status()
        return response.json()

    def close(self):
        self.session.close()
