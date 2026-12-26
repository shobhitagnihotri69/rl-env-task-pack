"""Author-side generator for the sqlite-dedupe-migration task's databases."""

import random
import sqlite3
import sys
from pathlib import Path

SCHEMA = """
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, name TEXT, created_at TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, total_cents INTEGER NOT NULL,
                     placed_at TEXT NOT NULL);
CREATE TABLE addresses (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, line TEXT NOT NULL);
"""
FIRST = "asha ravi meera kabir lena omar ivan zoe noah priya chen sara tom ana".split()
DOMAINS = ["gmail.com", "example.org", "corp.example", "mail.co"]


def variants(rng, email):
    forms = [email, email.upper(), " " + email, email + " ", email.capitalize(),
             "\t" + email.title() + "\n"]
    return rng.choice(forms)


def build(path: Path, seed: int, n_people: int, dup_rate: float, null_emails: int,
          orphans: int) -> None:
    rng = random.Random(seed)
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    users = []
    for p in range(n_people):
        base = f"{rng.choice(FIRST)}.{p}@{rng.choice(DOMAINS)}"
        copies = 1 + (rng.random() < dup_rate) + (rng.random() < dup_rate / 3)
        for _ in range(copies):
            created = None if rng.random() < 0.15 else (
                f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}T"
                f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:00Z")
            name = "" if rng.random() < 0.1 else base.split(".")[0].title()
            users.append((variants(rng, base), name, created))
    for _ in range(null_emails):
        users.append((None, "Guest", None))
    rng.shuffle(users)
    db.executemany("INSERT INTO users (email, name, created_at) VALUES (?, ?, ?)", users)
    ids = [r[0] for r in db.execute("SELECT id FROM users")]
    orders = []
    for _ in range(len(ids) * 3):
        orders.append((rng.choice(ids), rng.randint(99, 250000),
                       f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"))
    for _ in range(orphans):
        orders.append((max(ids) + rng.randint(1, 50), rng.randint(99, 9999), "2026-06-01"))
    rng.shuffle(orders)
    db.executemany("INSERT INTO orders (user_id, total_cents, placed_at) VALUES (?, ?, ?)", orders)
    addrs = []
    for uid in ids:
        for _ in range(rng.randint(0, 2)):
            addrs.append((uid, f"{rng.randint(1, 40)} {rng.choice(['MG Road', 'Park St', 'Lake View'])}"))
    db.executemany("INSERT INTO addresses (user_id, line) VALUES (?, ?)", addrs)
    db.commit()
    db.close()


def main() -> None:
    root = Path(sys.argv[1])
    root.mkdir(parents=True, exist_ok=True)
    build(root / "app.db", 5, 120, 0.3, 0, 0)
    build(root / "hidden_a.db", 41, 400, 0.4, 6, 3)
    build(root / "hidden_b.db", 97, 250, 0.6, 2, 0)


if __name__ == "__main__":
    main()
