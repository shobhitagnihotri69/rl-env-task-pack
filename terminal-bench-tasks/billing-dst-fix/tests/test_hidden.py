"""Hidden checks for /app/meter. test_gate_* must all pass or the reward is 0;
the reward is then the share of test_target_* that pass."""

import importlib
import random
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

APP = Path("/app/meter")
sys.path.insert(0, str(APP))
sys.path.insert(0, "/tests")

import reference_billing  # noqa: E402


@pytest.fixture(scope="module")
def daily_totals():
    module = importlib.import_module("meter")
    return module.daily_totals


def ev(i, ts, amount):
    return {"id": f"e{i}", "ts": ts, "amount": amount}


# ---------- gates: existing behaviour must keep working ----------

def test_gate_existing_suite_passes():
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "/tests/visible_suite"],
        cwd=APP, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-3000:]


def test_gate_return_format(daily_totals):
    out = daily_totals([ev(1, "2026-12-01T10:00:00Z", "2.5")], "UTC")
    assert out == {"2026-12-01": "2.50"}
    assert all(isinstance(v, str) for v in out.values())


def test_gate_stdlib_only():
    for path in (APP / "meter").rglob("*.py"):
        text = path.read_text()
        for banned in ("pytz", "dateutil", "pendulum", "arrow", "numpy", "pandas"):
            assert f"import {banned}" not in text and f"from {banned}" not in text, path


# ---------- targets: the three complaints ----------

def test_target_new_york_summer_midnight(daily_totals):
    # 04:30Z on Jul 15 is 00:30 EDT on Jul 15
    assert daily_totals([ev(1, "2026-07-15T04:30:00Z", "3.00")], "America/New_York") == {
        "2026-07-15": "3.00"}


def test_target_london_bst(daily_totals):
    # 23:30Z on Oct 24 is 00:30 BST on Oct 25 (BST ends later that night)
    assert daily_totals([ev(1, "2026-10-24T23:30:00Z", "1.00")], "Europe/London") == {
        "2026-10-25": "1.00"}


def test_target_sydney_daylight_time(daily_totals):
    # 13:30Z on Dec 10 is 00:30 AEDT (+11) on Dec 11
    assert daily_totals([ev(1, "2026-12-10T13:30:00Z", "1.00")], "Australia/Sydney") == {
        "2026-12-11": "1.00"}


def test_target_zone_outside_old_table(daily_totals):
    # Sao Paulo is UTC-3 with no DST; 02:00Z on Jun 2 is 23:00 on Jun 1
    assert daily_totals([ev(1, "2026-06-02T02:00:00Z", "4.00")], "America/Sao_Paulo") == {
        "2026-06-01": "4.00"}


def test_target_exact_cents(daily_totals):
    events = [ev(1, "2026-12-01T10:00:00Z", "0.2"), ev(2, "2026-12-01T11:00:00Z", "0.7")]
    assert daily_totals(events, "UTC") == {"2026-12-01": "0.90"}


def test_target_half_up_rounding(daily_totals):
    events = [ev(1, "2026-12-01T10:00:00Z", "0.1250"), ev(2, "2026-12-02T10:00:00Z", "2.0049")]
    assert daily_totals(events, "UTC") == {"2026-12-01": "0.13", "2026-12-02": "2.00"}


def test_target_duplicate_ids(daily_totals):
    events = [ev(1, "2026-12-01T10:00:00Z", "1.00"), ev(1, "2026-12-01T10:00:05Z", "1.00"),
              ev(2, "2026-12-01T12:00:00Z", "0.50")]
    assert daily_totals(events, "UTC") == {"2026-12-01": "1.50"}


@pytest.mark.parametrize("zone,start", [
    ("America/New_York", datetime(2026, 3, 1, tzinfo=timezone.utc)),
    ("Europe/Berlin", datetime(2026, 10, 18, tzinfo=timezone.utc)),
])
def test_target_month_of_real_traffic(daily_totals, zone, start):
    rng = random.Random(f"{zone}{start}")
    events = []
    for i in range(1500):
        ts = start + timedelta(seconds=rng.randint(0, 16 * 86400))
        amount = f"{rng.randint(0, 99999) / 10000:.4f}"
        events.append(ev(i, ts.strftime("%Y-%m-%dT%H:%M:%SZ"), amount))
        if rng.random() < 0.05:  # webhook retry
            events.append(dict(events[-1], ts=(ts + timedelta(seconds=3)).strftime("%Y-%m-%dT%H:%M:%SZ")))
    rng.shuffle(events)
    assert daily_totals(events, zone) == reference_billing.daily_totals(events, zone)
