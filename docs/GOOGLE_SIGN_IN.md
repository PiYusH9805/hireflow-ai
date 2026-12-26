# Google sign-in for HireFlow

Google sign-in is already implemented in the application. To complete local setup:

1. In Google Cloud Console, enable/configure the OAuth consent screen. If the app is in testing mode, add `owner@example.com` as a test user.
2. Create a Google OAuth client of type **Web application**. Add `http://localhost:8501/oauth2callback` as an authorized redirect URI.
3. Open `.streamlit/secrets.toml` and append the following section, replacing the client ID and client secret with the values from Google Cloud. Generate a cookie secret locally with the command below. Do not share this file.

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "PASTE_A_RANDOM_COOKIE_SECRET"
client_id = "PASTE_GOOGLE_WEB_CLIENT_ID"
client_secret = "PASTE_GOOGLE_WEB_CLIENT_SECRET"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

4. Restart Streamlit and select **Continue with Google**. Sign in as `owner@example.com`. Only an email-verified Google identity on the configured allow-list can enter.

Google sign-in and Google Calendar are separate OAuth configurations. For Calendar setup see `docs/GOOGLE_CALENDAR.md`.
