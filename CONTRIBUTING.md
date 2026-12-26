# Contributing to HireFlow AI

Start with a small, reproducible case. For example, if a quote loses its source after a line break, add a synthetic paragraph to the citation tests and show which words should match. Never submit a real resume, candidate email or production database.

## Run the offline tests

Fork the repository and clone your fork. From its root, use Python 3.13 in a clean virtual environment.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Then run

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p "test_citation_formatting.py" -v
python -m unittest discover -s tests -v
```

Leave credentials and personal data out of the checkout. Use mocks for model, email and calendar calls. Live integration testing requires separate configuration and can incur charges.

## Choose a change

- For source matching, start with [citation tests](tests/test_citation_formatting.py). Preserve exact evidence when normalizing whitespace.
- For storage and access changes, check [job ownership](tests/test_job_ownership.py) and [application ownership](tests/test_application_ownership.py). Include a second recruiter who must be denied access.
- For scheduling, test both cancellation and explicit confirmation. Keep external actions under recruiter control.

## Submit a pull request

Create a branch on your fork. Explain the behavior before and after the change, link the relevant issue if there is one, and list the commands you ran. Describe any database migration or change in what leaves the machine. Check the staged diff for personal data. Submit to `main` and update the relevant documentation.

For sensitive reports use [the security policy](SECURITY.md). For ordinary bugs and proposals, use [GitHub Issues](https://github.com/PiYusH9805/hireflow-ai/issues/new/choose).
