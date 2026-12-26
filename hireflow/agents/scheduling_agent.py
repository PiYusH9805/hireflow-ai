"""Agent 5: deterministic slot planning over verified calendar availability.

LLMs are deliberately not used for date arithmetic or conflict decisions.
This agent never writes to a calendar; the approval workflow owns that tool.
"""
from datetime import date, datetime, time, timedelta
from hireflow.schemas.resumes import WorkflowError
from hireflow.schemas.scheduling import UTC, instant, zone


def local_instant(day, clock, tz):
    """Reject nonexistent and ambiguous wall times instead of guessing DST folds."""
    naive = datetime.combine(day, clock)
    candidates = set()
    for fold in (0, 1):
        utc = naive.replace(tzinfo=tz, fold=fold).astimezone(UTC)
        if utc.astimezone(tz).replace(tzinfo=None) == naive:
            candidates.add(utc)
    if len(candidates) != 1:
        raise WorkflowError('This local time is ambiguous or missing due to daylight saving. Choose another time.')
    return candidates.pop()


def validate_window(first_day, days, work_start, work_end, timezone_name, weekdays, now):
    tz = zone(timezone_name)
    if not isinstance(first_day, date) or type(days) is not int or not 1 <= days <= 14:
        raise WorkflowError('Search between 1 and 14 days.')
    today = instant(now).astimezone(tz).date()
    if not today <= first_day <= today + timedelta(days=90):
        raise WorkflowError('Choose a start date from today to 90 days ahead.')
    if not isinstance(work_start, time) or not isinstance(work_end, time) or work_start >= work_end:
        raise WorkflowError('Working hours must end after they start on the same day.')
    if work_start.tzinfo or work_end.tzinfo or work_start.second or work_end.second:
        raise WorkflowError('Use local working hours at minute precision.')
    if not weekdays or any(type(n) is not int or n not in range(7) for n in weekdays):
        raise WorkflowError('Select at least one valid working day.')
    return (local_instant(first_day, time.min, tz),
            local_instant(first_day + timedelta(days=days), time.min, tz))


def overlaps(start, end, busy, buffer_minutes=15):
    pad = timedelta(minutes=buffer_minutes)
    for item in busy:
        a, b = instant(item['start']), instant(item['end'])
        if b <= a:
            raise WorkflowError('Calendar returned an invalid busy interval; no slots can be trusted.')
        if start < b + pad and end > a - pad:
            return True
    return False


def suggest_slots(first_day, days, work_start, work_end, timezone_name, weekdays,
                  duration, busy, now=None, limit=5):
    now = instant(now or datetime.now(UTC))
    validate_window(first_day, days, work_start, work_end, timezone_name, weekdays, now)
    if duration not in (30, 45, 60, 90) or not 1 <= limit <= 10:
        raise WorkflowError('Use a supported interview duration and at most ten suggestions.')
    tz = zone(timezone_name)
    result = []
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        if day.weekday() not in weekdays:
            continue
        cursor = datetime.combine(day, work_start)
        wall_end = datetime.combine(day, work_end)
        while cursor < wall_end:
            try:
                start = local_instant(day, cursor.time(), tz)
                end = start + timedelta(minutes=duration)
                local_end = end.astimezone(tz).replace(tzinfo=None)
                if (start >= now + timedelta(hours=2) and local_end <= wall_end
                        and local_end > cursor and not overlaps(start, end, busy)):
                    result.append({'start': start.isoformat(), 'end': end.isoformat(), 'timezone': timezone_name})
                    if len(result) == limit:
                        return result
            except WorkflowError as error:
                if 'daylight saving' not in str(error):
                    raise
            cursor += timedelta(minutes=15)
    return result
