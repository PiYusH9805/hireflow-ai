"""Run one local monitoring pass. Intended for Windows Task Scheduler."""
import argparse
from hireflow.repositories.jobs import init_database
from hireflow.repositories.applications import init_applications
from hireflow.repositories.monitoring import collect_due_alerts


def main():
    parser = argparse.ArgumentParser(description='Create due local application-review alerts.')
    parser.add_argument('--owner', required=True, help='Authorized recruiter email')
    args = parser.parse_args()
    init_database()
    init_applications()
    count = collect_due_alerts(args.owner)
    print(f'Monitoring pass complete: {count} new local review alert(s).')


if __name__ == '__main__':
    main()
