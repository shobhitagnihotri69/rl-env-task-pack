"""Turn metered usage events into per-day invoice lines in the customer's own time zone."""

from datetime import datetime, timedelta

# Hours from UTC for each billing time zone we support.
OFFSETS = {
    "UTC": 0,
    "Asia/Kolkata": 5.5,
    "Europe/London": 0,
    "Europe/Berlin": 1,
    "America/New_York": -5,
    "America/Los_Angeles": -8,
    "Australia/Sydney": 10,
}


def _local_day(ts: str, tz_name: str) -> str:
    utc = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    return (utc + timedelta(hours=OFFSETS[tz_name])).strftime("%Y-%m-%d")


def daily_totals(events, tz_name):
    """Return {"YYYY-MM-DD": "12.34"} for the customer's local billing days.

    ``events`` is an iterable of dicts with ``id``, ``ts`` (UTC, "...Z") and
    ``amount`` (a decimal string with up to 4 places).
    """
    totals = {}
    for event in events:
        day = _local_day(event["ts"], tz_name)
        totals[day] = totals.get(day, 0.0) + float(event["amount"])
    return {day: f"{int(total * 100) / 100:.2f}" for day, total in sorted(totals.items())}
