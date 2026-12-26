"""Google Calendar adapter. No API request is made during module import."""
import json
import os
import tempfile
from pathlib import Path
from urllib.parse import quote
from hireflow.repositories import jobs
from hireflow.schemas.resumes import WorkflowError
from hireflow.schemas.scheduling import email, instant

SCOPES = ['https://www.googleapis.com/auth/calendar.events',
          'https://www.googleapis.com/auth/calendar.freebusy',
          'https://www.googleapis.com/auth/userinfo.email', 'openid']
BASE = 'https://www.googleapis.com/calendar/v3'


class CalendarWriteRejected(WorkflowError):
    """A definite HTTP rejection: no successful creation to reconcile."""


def token_path():
    return jobs.DATA_DIR / 'google_calendar_token.json'


def save_token(credentials, account):
    path = token_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Atomic replacement keeps a refresh interruption from corrupting the token.
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,
                                     prefix='google-token-',suffix='.tmp',delete=False) as handle:
        temporary = Path(handle.name)
        json.dump({'account': account, 'credentials': json.loads(credentials.to_json())}, handle)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def account_status():
    try:
        return email(json.loads(token_path().read_text(encoding='utf-8'))['account'])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def connect(client_file, expected_account):
    """Explicit local CLI sign-in, using Google's maintained OAuth library."""
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import AuthorizedSession
    expected_account = email(expected_account)
    try:
        config = json.loads(Path(client_file).read_text(encoding='utf-8'))
        installed = config['installed']
        if (installed['auth_uri'] != 'https://accounts.google.com/o/oauth2/auth'
                or installed['token_uri'] != 'https://oauth2.googleapis.com/token'):
            raise ValueError()
    except (OSError, ValueError, KeyError, TypeError):
        raise WorkflowError('Download a Desktop app OAuth client JSON into data/google_oauth_client.json.') from None
    flow = InstalledAppFlow.from_client_config(config, SCOPES, autogenerate_code_verifier=True)
    credentials = flow.run_local_server(host='localhost', port=0, open_browser=True,
        timeout_seconds=120, prompt='consent', login_hint=expected_account,
        authorization_prompt_message='Finish Google sign-in in the browser window.',
        success_message='HireFlow sign-in completed. You can close this tab.')
    with AuthorizedSession(credentials) as session:
        response = session.get('https://www.googleapis.com/oauth2/v2/userinfo', timeout=30)
        if response.status_code != 200:
            raise WorkflowError('Google account identity could not be verified.')
        info = response.json()
    if not info.get('verified_email') or email(info.get('email', '')) != expected_account:
        raise WorkflowError('The signed-in account does not match the requested recruiter account. Connect again.')
    if not credentials.refresh_token or not credentials.has_scopes(SCOPES):
        raise WorkflowError('Required Calendar permissions were not granted. Connect again and allow the requested access.')
    save_token(credentials, expected_account)
    return expected_account


class GoogleCalendar:
    def __init__(self):
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import AuthorizedSession
            data = json.loads(token_path().read_text(encoding='utf-8'))
            self.account = email(data['account'])
            self.credentials = Credentials.from_authorized_user_info(data['credentials'], SCOPES)
            self.session = AuthorizedSession(self.credentials)
        except (ImportError, OSError, ValueError, KeyError, TypeError):
            raise WorkflowError('Connect Google Calendar first using connect_google_calendar.py. See docs/GOOGLE_CALENDAR.md.') from None

    def close(self):
        self.session.close()

    def request(self, method, path, payload=None, params=None, allow_missing=False, allow_conflict=False):
        try:
            response = self.session.request(method, BASE + path, json=payload, params=params, timeout=30)
            save_token(self.credentials, self.account)
            if response.status_code == 404 and allow_missing:
                return None
            if response.status_code == 409 and allow_conflict:
                return {'conflict': True}
            if method == 'POST' and path.endswith('/events') and response.status_code in (400,401,403,404,429):
                raise CalendarWriteRejected(f'Google rejected event creation (HTTP {response.status_code}). Fix account permissions or quota, then approve again.')
            if not response.ok:
                raise WorkflowError(f'Google Calendar request failed (HTTP {response.status_code}). Check account permissions, API access or quota.')
            return response.json()
        except WorkflowError:
            raise
        except Exception:
            raise WorkflowError('Google Calendar could not complete the request. Reconnect if access expired; check the booking outcome before retrying any write.') from None

    def busy(self, start, end):
        data = self.request('POST', '/freeBusy', {'timeMin': instant(start).isoformat(),
            'timeMax': instant(end).isoformat(), 'items': [{'id': self.account}]})
        entry = data.get('calendars', {}).get(self.account)
        if not isinstance(entry, dict) or entry.get('errors') or not isinstance(entry.get('busy'), list):
            raise WorkflowError('Google did not return complete calendar availability. No slot can be approved.')
        result = []
        for item in entry['busy']:
            try:
                a, b = instant(item['start']), instant(item['end'])
            except (KeyError, TypeError):
                raise WorkflowError('Google returned an unreadable busy interval.') from None
            if b <= a:
                raise WorkflowError('Google returned an invalid busy interval.')
            result.append({'start': a.isoformat(), 'end': b.isoformat()})
        return result

    def get_event(self, event_id):
        return self.request('GET', f'/calendars/{quote(self.account, safe="")}/events/{event_id}', allow_missing=True)

    def insert_event(self, payload):
        result = self.request('POST', f'/calendars/{quote(self.account, safe="")}/events', payload,
                              params={'sendUpdates': 'all'}, allow_conflict=True)
        if result.get('conflict'):
            return self.get_event(payload['id'])
        return result
