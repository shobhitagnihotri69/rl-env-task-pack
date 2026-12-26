#!/usr/bin/env python3
"""Migrate the shop database from schema v1 to v2 (reference solution)."""

import sqlite3
import sys


def migrate(path: str) -> None:
    db = sqlite3.connect(path, isolation_level=None)
    try:
        if db.execute("PRAGMA user_version").fetchone()[0] >= 2:
            return
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute(
            "SELECT id, email, name, created_at FROM users WHERE email IS NOT NULL ORDER BY id"
        ).fetchall()
        groups: dict[str, list[tuple]] = {}
        for row in rows:
            groups.setdefault(row[1].strip().lower(), []).append(row)
        for email, members in groups.items():
            keep = members[0]
            name = next((m[2] for m in members if m[2]), keep[2])
            created = min((m[3] for m in members if m[3] is not None), default=None)
            dup_ids = [m[0] for m in members[1:]]
            for dup in dup_ids:
                db.execute("UPDATE orders SET user_id = ? WHERE user_id = ?", (keep[0], dup))
                db.execute("UPDATE addresses SET user_id = ? WHERE user_id = ?", (keep[0], dup))
                db.execute("DELETE FROM users WHERE id = ?", (dup,))
            db.execute(
                "UPDATE users SET email = ?, name = ?, created_at = ? WHERE id = ?",
                (email, name, created, keep[0]),
            )
        db.execute(
            "DELETE FROM addresses WHERE id NOT IN "
            "(SELECT MIN(id) FROM addresses GROUP BY user_id, line)"
        )
        db.execute("CREATE UNIQUE INDEX users_email_unique ON users(email)")
        db.execute("PRAGMA user_version = 2")
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate(sys.argv[1])
