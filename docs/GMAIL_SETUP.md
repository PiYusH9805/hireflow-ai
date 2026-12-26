# Recruiter Gmail setup

This local integration uses a separate Google OAuth token with the `gmail.send` scope. Google sign-in and Calendar permissions do not automatically provide Gmail permissions. It sends one explicitly reviewed message at a time; it is not bulk mail or automatic rejection.

1. Enable the Gmail API in your Google Cloud project. Configure the OAuth consent screen and add your recruiter account as a test user if applicable.
2. Create a **Desktop app** OAuth client. Place its downloaded JSON at `data/google_oauth_client.json` (the same Desktop client file can also be used by Calendar). Keep it private.
3. In the project terminal run:

```powershell
.\.venv\Scripts\python.exe connect_gmail.py --account owner@example.com
```

4. Sign in and grant the requested permissions in your own browser. The Gmail account must match the signed-in recruiter. The token is saved under `data/gmail_token.json`; do not share or commit it.
5. Restart the app. Open **Recruiter email**, enter the recipient, subject and body, save the draft, review it, and explicitly approve sending. Replace all placeholders first.

The outbox marks an attempted send before calling Gmail. A timeout or unrecognized response becomes `Uncertain`; a process crash may leave `Sending`. In both cases, check Gmail Sent before composing anything else. The application does not automatically retry. Gmail API acceptance does not prove recipient delivery. This local SQLite workflow is intended for a controlled demo, not production bulk communication.
