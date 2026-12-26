from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import re
from datetime import datetime, timezone
from hireflow.schemas.resumes import WorkflowError

UTC = timezone.utc


def instant(value):
    try:
        result = datetime.fromisoformat(value.replace('Z', '+00:00')) if isinstance(value, str) else value
        if not isinstance(result, datetime) or result.tzinfo is None or result.utcoffset() is None:
            raise ValueError()
        return result.astimezone(UTC)
    except (ValueError, TypeError, AttributeError):
        raise WorkflowError('Use a complete date/time with a timezone.') from None


def zone(name):
    try:
        return ZoneInfo(name)
    except (ValueError, TypeError, ZoneInfoNotFoundError):
        raise WorkflowError('Use an IANA timezone such as Asia/Kolkata. Install project requirements if timezone data is missing.') from None


def email(value):
    value = value.strip().lower()
    if len(value) > 254 or not re.fullmatch(r'[a-z0-9.!#$%&\'*+/=?^_`{|}~-]+@[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,63}', value):
        raise WorkflowError('Enter a valid candidate email address.')
    return value