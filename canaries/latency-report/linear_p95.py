#!/usr/bin/env python3
"""Incident report over gateway access logs (reference solution)."""

import gzip
import json
import math
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

LINE = re.compile(
    r'^\S+ \S+ \S+ \[(?P<ts>\d{2}/[A-Z][a-z]{2}/\d{4}:\d{2}:\d{2}:\d{2} [+-]\d{4})\] '
    r'"(?P<method>[A-Z]+) (?P<target>\S+) HTTP/\d\.\d" (?P<status>\d{3}) \d+ '
    r'rt=(?P<rt>\d+\.\d{3})$'
)
UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def parse_utc(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def endpoint(method: str, target: str) -> str:
    path = target.split("?", 1)[0]
    parts = []
    for seg in path.split("/"):
        if seg.isdigit() and seg.isascii():
            seg = "{id}"
        elif UUID.match(seg):
            seg = "{uuid}"
        parts.append(seg)
    return f"{method} {'/'.join(parts)}"


def lines(log_dir: Path):
    for path in sorted(log_dir.iterdir()):
        name = path.name
        if name == "access.log" or re.fullmatch(r"access\.log\.\d+", name):
            opener = open
        elif re.fullmatch(r"access\.log\.\d+\.gz", name):
            opener = gzip.open
        else:
            continue
        with opener(path, "rt", encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                yield raw.rstrip("\n").rstrip("\r")


def main() -> int:
    log_dir, start, end = Path(sys.argv[1]), parse_utc(sys.argv[2]), parse_utc(sys.argv[3])
    skipped = 0
    times: dict[str, list[int]] = defaultdict(list)
    errors: dict[str, int] = defaultdict(int)
    for text in lines(log_dir):
        if not text.strip():
            continue
        m = LINE.match(text)
        if not m:
            skipped += 1
            continue
        try:
            ts = datetime.strptime(m["ts"], "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc)
        except ValueError:
            skipped += 1
            continue
        if not (start <= ts < end):
            continue
        key = endpoint(m["method"], m["target"])
        if key.split(" ", 1)[1] == "/healthz":
            continue
        secs, frac = m["rt"].split(".")
        times[key].append(int(secs) * 1000 + int(frac))
        if int(m["status"]) >= 500:
            errors[key] += 1
    out = {"total_requests": sum(len(v) for v in times.values()), "skipped_lines": skipped,
           "endpoints": {}}
    for key, vals in times.items():
        vals.sort()
        rank = math.ceil(0.95 * len(vals))
        out["endpoints"][key] = {
            "count": len(vals),
            "p95_ms": round(__import__("statistics").quantiles(vals, n=20, method="inclusive")[18]) if len(vals) > 1 else vals[0],
            "error_rate": round(errors[key] / len(vals), 4),
        }
    json.dump(out, sys.stdout, sort_keys=True)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
