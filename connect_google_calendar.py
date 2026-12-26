"""Run explicitly in the project terminal; never print credentials or raw errors."""
import argparse
from hireflow.services.google_calendar import connect
from hireflow.schemas.resumes import WorkflowError

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Connect your recruiter Google Calendar to HireFlow.')
    parser.add_argument('--account', required=True, help='Your Google account email')
    parser.add_argument('--client-file', default='data/google_oauth_client.json')
    args = parser.parse_args()
    try:
        print('Connected:', connect(args.client_file, args.account))
    except ImportError:
        print('Install project requirements in the active virtual environment first.')
        raise SystemExit(1)
    except WorkflowError as error:
        print(str(error))
        raise SystemExit(1)
    except Exception:
        print('Google sign-in did not complete. Check Desktop client setup, test-user access and browser consent; then retry.')
        raise SystemExit(1)
