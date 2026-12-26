"""One-time local Google OAuth consent for Gmail sending."""
import argparse
import json
import os
import tempfile
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import AuthorizedSession
from hireflow.schemas.scheduling import email
from hireflow.schemas.resumes import WorkflowError
from hireflow.services.gmail_delivery import SCOPES, token_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--account', required=True)
    parser.add_argument('--client', default='data/google_oauth_client.json')
    args = parser.parse_args()
    account = email(args.account)
    config = json.loads(Path(args.client).read_text(encoding='utf-8'))
    installed = config['installed']
    if installed['auth_uri'] != 'https://accounts.google.com/o/oauth2/auth' or installed['token_uri'] != 'https://oauth2.googleapis.com/token':
        raise WorkflowError('Use a Google Desktop OAuth client file.')
    flow = InstalledAppFlow.from_client_config(config, SCOPES, autogenerate_code_verifier=True)
    credentials = flow.run_local_server(host='localhost', port=0, open_browser=True, timeout_seconds=120, prompt='consent', login_hint=account)
    with AuthorizedSession(credentials) as session:
        response = session.get('https://www.googleapis.com/oauth2/v2/userinfo', timeout=30)
        response.raise_for_status()
        info = response.json()
    if info.get('verified_email') is not True or email(info.get('email', '')) != account or not credentials.refresh_token or not credentials.has_scopes(SCOPES):
        raise WorkflowError('Google account or granted permissions did not match. Connect again.')
    path = token_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump({'account': account, 'credentials': json.loads(credentials.to_json())}, handle)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    print('Gmail connected. No email was sent.')


if __name__ == '__main__':
    main()
