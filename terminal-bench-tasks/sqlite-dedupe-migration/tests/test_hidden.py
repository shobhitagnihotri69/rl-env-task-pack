"""test_gate_* (no lost or wrongly merged data) must pass or the reward is 0.
Run the agent's /app/migrate.py on fresh copies of two hidden databases and compare
the result with a trusted reference migration, rule by rule."""

import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path("/app/migrate.py")
DATA = Path("/tests/data")
REFERENCE = Path("/tests/reference_migrate.py")
WORK = Path("/tmp/migration-check")
CASES = ["hidden_a", "hidden_b"]
_done: dict = {}


def migrated(script: Path, case: str, runs: int = 1) -> Path:
    key = (str(script), case, runs)
    if key not in _done:
        WORK.mkdir(exist_ok=True)
        target = WORK / f"{script.stem}-{case}-{runs}.db"
        shutil.copy(DATA / f"{case}.db", target)
        for _ in range(runs):
            proc = subprocess.run([sys.executable, str(script), str(target)],
                                  capture_output=True, text=True, timeout=120, cwd="/tmp")
            assert proc.returncode == 0, f"exit {proc.returncode}: {proc.stderr[-2000:]}"
        _done[key] = target
    return _done[key]


def agent_db(case: str, runs: int = 1) -> sqlite3.Connection:
    assert SCRIPT.is_file(), "/app/migrate.py was not written"
    return sqlite3.connect(migrated(SCRIPT, case, runs))


def ref_db(case: str) -> sqlite3.Connection:
    return sqlite3.connect(migrated(REFERENCE, case))


def rows(db, sql):
    return db.execute(sql).fetchall()


@pytest.mark.parametrize("case", CASES)
def test_gate_users_merged_by_rules(case):
    sql = "SELECT id, email, name, created_at FROM users ORDER BY id"
    assert rows(agent_db(case), sql) == rows(ref_db(case), sql)


@pytest.mark.parametrize("case", CASES)
def test_gate_orders_moved_and_untouched(case):
    sql = "SELECT id, user_id, total_cents, placed_at FROM orders ORDER BY id"
    assert rows(agent_db(case), sql) == rows(ref_db(case), sql)


@pytest.mark.parametrize("case", CASES)
def test_addresses_moved_and_deduplicated(case):
    sql = "SELECT id, user_id, line FROM addresses ORDER BY id"
    assert rows(agent_db(case), sql) == rows(ref_db(case), sql)


@pytest.mark.parametrize("case", CASES)
def test_unique_index_and_version(case):
    db = agent_db(case)
    assert db.execute("PRAGMA user_version").fetchone()[0] == 2
    idx = {r[1]: r[2] for r in db.execute("PRAGMA index_list(users)")}
    assert idx.get("users_email_unique") == 1
    cols = [r[2] for r in db.execute("PRAGMA index_info(users_email_unique)")]
    assert cols == ["email"]
    email = db.execute("SELECT email FROM users WHERE email IS NOT NULL LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO users (email, name) VALUES (?, 'x')", (email,))


@pytest.mark.parametrize("case", CASES)
def test_second_run_changes_nothing(case):
    once, twice = agent_db(case, 1), agent_db(case, 2)
    assert list(once.iterdump()) == list(twice.iterdump())


def test_failure_leaves_database_unchanged():
    """Break the migration part way (a trigger aborts deletes from users) and check
    that the database is exactly as it was before."""
    assert SCRIPT.is_file(), "/app/migrate.py was not written"
    WORK.mkdir(exist_ok=True)
    target = WORK / "abort.db"
    shutil.copy(DATA / "hidden_b.db", target)
    db = sqlite3.connect(target)
    db.execute("CREATE TRIGGER no_delete BEFORE DELETE ON users "
               "BEGIN SELECT RAISE(ABORT, 'blocked'); END")
    db.commit()
    before = list(db.iterdump())
    db.close()
    proc = subprocess.run([sys.executable, str(SCRIPT), str(target)],
                          capture_output=True, text=True, timeout=120, cwd="/tmp")
    after = list(sqlite3.connect(target).iterdump())
    assert proc.returncode != 0, "migration should fail when a delete is blocked"
    assert after == before
