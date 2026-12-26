# Reporting security concerns

Do not post credentials, private candidate information or exploit details in public issues. Use the **Security** tab's **Report a vulnerability** option if available. Otherwise open a public issue titled **Private security contact requested** with only a request for a private channel. Wait for a private channel before sharing details.

In private, include the affected commit, environment, expected access boundary, observed behavior and a minimal example using fictitious recruiters and candidates. Remove tokens, cookies and identifiers from logs.

For accidental credential exposure, revoke or rotate the credential at the provider immediately. Removing a file from the latest commit alone leaves earlier copies accessible.

## Review boundaries

Check recruiter isolation, resume storage, source attribution, OAuth tokens and approval before external actions. Run local examples with synthetic data. The development server should remain bound to localhost.
