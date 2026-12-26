"""Run the agent's /app/report.py on two hidden log sets (never shown to the agent) and compare
its output with a trusted reference implementation, field by field."""

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path("/app/report.py")
DATA = Path("/tests/data")
REFERENCE = Path("/tests/reference.py")

CASES = {
    # hidden: exact-boundary lines at start (kept) and end (dropped), 4 rotated files
    "hidden_a": ("hidden_a", "2026-11-02T23:40:00Z", "2026-11-03T00:40:00Z"),
    # hidden: every line written in +0530, window crosses New Year in UTC
    "hidden_b": ("hidden_b", "2026-12-31T23:30:00Z", "2027-01-01T00:30:00Z"),
}

_cache: dict = {}


def run(script: Path, case: str) -> dict:
    key = (str(script), case)
    if key not in _cache:
        folder, start, end = CASES[case]
        proc = subprocess.run(
            [sys.executable, str(script), str(DATA / folder), start, end],
            capture_output=True, text=True, timeout=120, cwd="/tmp",
        )
        assert proc.returncode == 0, f"exit {proc.returncode}: {proc.stderr[-2000:]}"
        _cache[key] = json.loads(proc.stdout)
    return _cache[key]


def agent(case: str) -> dict:
    assert SCRIPT.is_file(), "/app/report.py was not written"
    return run(SCRIPT, case)


def expected(case: str) -> dict:
    return run(REFERENCE, case)


@pytest.mark.parametrize("case", CASES)
def test_totals(case):
    got, want = agent(case), expected(case)
    assert got["total_requests"] == want["total_requests"]
    assert got["skipped_lines"] == want["skipped_lines"]


@pytest.mark.parametrize("case", CASES)
def test_endpoint_keys_and_counts(case):
    got, want = agent(case), expected(case)
    assert {k: v["count"] for k, v in got["endpoints"].items()} == {
        k: v["count"] for k, v in want["endpoints"].items()
    }


@pytest.mark.parametrize("case", CASES)
def test_p95(case):
    got, want = agent(case), expected(case)
    assert set(got["endpoints"]) == set(want["endpoints"])
    for k, v in want["endpoints"].items():
        assert got["endpoints"][k]["p95_ms"] == v["p95_ms"], k


@pytest.mark.parametrize("case", CASES)
def test_error_rate(case):
    got, want = agent(case), expected(case)
    assert set(got["endpoints"]) == set(want["endpoints"])
    for k, v in want["endpoints"].items():
        assert math.isclose(got["endpoints"][k]["error_rate"], v["error_rate"], abs_tol=1e-4), k
