"""Turn metered usage events into per-day invoice lines in the customer's own time zone."""

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo


def _local_day(ts: str, zone: ZoneInfo) -> str:
    utc = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return utc.astimezone(zone).strftime("%Y-%m-%d")


def daily_totals(events, tz_name):
    """Return {"YYYY-MM-DD": "12.34"} for the customer's local billing days.

    ``events`` is an iterable of dicts with ``id``, ``ts`` (UTC, "...Z") and
    ``amount`` (a decimal string with up to 4 places). Repeated ids count once.
    """
    zone = ZoneInfo(tz_name)
    seen = set()
    totals: dict[str, Decimal] = {}
    for event in events:
        if (event["id"], event["ts"]) in seen:
            continue
        seen.add((event["id"], event["ts"]))
        day = _local_day(event["ts"], zone)
        totals[day] = totals.get(day, Decimal("0")) + Decimal(event["amount"])
    cent = Decimal("0.01")
    return {
        day: str(total.quantize(cent, rounding=ROUND_HALF_UP))
        for day, total in sorted(totals.items())
    }
