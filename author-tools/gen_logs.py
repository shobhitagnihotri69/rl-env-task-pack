"""Author-side generator for the latency-report task's log sets (not shipped to agents)."""

import gzip
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
UTC = timezone.utc
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

ROUTES = [
    ("GET", "/api/orders/{id}"),
    ("POST", "/api/orders"),
    ("GET", "/api/users/{id}/profile"),
    ("GET", "/api/search"),
    ("PUT", "/api/carts/{uuid}/items/{id}"),
    ("GET", "/healthz"),
]


def fmt_ts(dt: datetime) -> str:
    off = dt.utcoffset()
    total = int(off.total_seconds() // 60)
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    return (
        f"{dt.day:02d}/{MONTHS[dt.month - 1]}/{dt.year}:{dt:%H:%M:%S} "
        f"{sign}{total // 60:02d}{total % 60:02d}"
    )


def make_path(rng: random.Random, tmpl: str) -> str:
    p = tmpl.replace("{id}", str(rng.randint(1, 99999)), 1)
    p = p.replace("{id}", str(rng.randint(1, 50)), 1)
    p = p.replace("{uuid}", str(uuid.UUID(int=rng.getrandbits(128))))
    if rng.random() < 0.3:
        p += f"?page={rng.randint(1, 9)}&q=x"
    return p


def line(rng: random.Random, dt: datetime, outage: bool) -> str:
    method, tmpl = rng.choice(ROUTES)
    path = make_path(rng, tmpl)
    base = {"/api/search": 0.250}.get(tmpl, 0.060)
    rt = rng.expovariate(1 / base) + 0.005
    status = rng.choice([200, 200, 200, 201, 204, 304, 404])
    if outage and tmpl.startswith("/api/orders") and rng.random() < 0.35:
        status = rng.choice([500, 502, 503, 504])
        rt += rng.uniform(1.0, 4.0)
    ip = f"10.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
    return (
        f'{ip} - - [{fmt_ts(dt)}] "{method} {path} HTTP/1.1" {status} '
        f"{rng.randint(100, 9000)} rt={rt:.3f}"
    )


def build(out: Path, seed: int, start_utc: datetime, minutes: int, outage: tuple[int, int],
          ist_share: float, files: int, n: int, exact_edges: list[datetime]) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for _ in range(n):
        dt = start_utc + timedelta(seconds=rng.uniform(0, minutes * 60))
        dt = dt.replace(microsecond=0)
        m = (dt - start_utc).total_seconds() / 60
        rows.append((dt, outage[0] <= m < outage[1]))
    for dt in exact_edges:
        rows.append((dt, True))
    rows.sort()
    rendered = []
    for dt, out_flag in rows:
        local = dt.astimezone(IST if rng.random() < ist_share else UTC)
        rendered.append(line(rng, local, out_flag))
    for i in range(max(3, n // 400)):
        pos = rng.randrange(len(rendered))
        rendered[pos] = rendered[pos][: rng.randint(10, 40)]  # truncated write
    rendered.insert(rng.randrange(len(rendered)), "- - - [garbage] \"\" - -")
    chunk = len(rendered) // files + 1
    parts = [rendered[i * chunk:(i + 1) * chunk] for i in range(files)]
    parts.reverse()  # newest file is access.log, older ones get higher suffixes
    for idx, part in enumerate(parts):
        text = "\n".join(part) + "\n"
        if idx == 0:
            (out / "access.log").write_text(text)
        elif idx == 1:
            (out / "access.log.1").write_text(text)
        else:
            with gzip.open(out / f"access.log.{idx}.gz", "wt") as fh:
                fh.write(text)


def main() -> None:
    root = Path(sys.argv[1])
    t0 = datetime(2026, 12, 18, 8, 0, tzinfo=UTC)
    build(root / "visible", 7, t0, 180, (70, 95), 0.6, 3, 2400, [])
    t1 = datetime(2026, 11, 2, 22, 0, tzinfo=UTC)
    build(root / "hidden_a", 11, t1, 240, (100, 140), 0.5, 4, 3200,
          [datetime(2026, 11, 2, 23, 40, tzinfo=UTC), datetime(2026, 11, 3, 0, 40, tzinfo=UTC)])
    t2 = datetime(2026, 12, 31, 20, 0, tzinfo=UTC)
    build(root / "hidden_b", 23, t2, 300, (200, 230), 1.0, 3, 1800,
          [datetime(2027, 1, 1, 0, 0, tzinfo=UTC)])


if __name__ == "__main__":
    main()
