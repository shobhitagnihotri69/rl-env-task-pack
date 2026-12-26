# RL task pack: Terminal-Bench tasks and an OpenEnv environment

Sample RL tasks built so the reward means what it says. Every task ships with a reference
solution, a hidden verifier, and deliberately wrong answers that prove the verifier can't be
gamed.

## Terminal-Bench 2.0 tasks (Harbor format)

| Task | Agent's job | Graded on |
|---|---|---|
| `latency-report` | Write a reusable report script over rotated, gzipped gateway logs with mixed UTC offsets (nearest-rank p95, error rates, path normalisation) | 2 hidden log sets |
| `billing-dst-fix` | Fix daylight-saving day boundaries, exact cents with half-up rounding, and double-counted webhook retries | Old tests as a gate, then 9 hidden target tests |
| `sqlite-dedupe-migration` | Merge duplicate customer accounts, move orders and addresses, add a unique index; all-or-nothing and re-runnable | 2 hidden databases, forced-failure rollback and re-run checks |

Hidden data and tests live only in a separate verifier container.

## Reward checks

| Run | latency-report | billing-dst-fix | sqlite-dedupe-migration |
|---|---|---|---|
| Reference solution (`-a oracle`) | 1.0 | 1.0 | 1.0 |
| Do nothing (`-a nop`) | 0 | 0 | 0 |
| Wrong answers in `canaries/` | 0 to 0.75 | 0 to 0.89 | 0 to 0.86 |
| Hard-coded sample output | 0 | n/a | n/a |

Wrong answers tried: no time-zone conversion, linear-interpolation p95, skipping `.gz` files,
counting `/healthz`, hard-coded output; fixing only time zones, banker's rounding,
de-duplicating on the wrong key, importing a banned library; no whitespace strip, orders not
moved, no address clean-up, no transaction, not re-runnable.

## OpenEnv environment: `openenv/sql_dedupe_env`

A multi-step SQL tool-use task. Each `reset(seed)` generates a fresh messy shop database; the
agent merges duplicate accounts by written rules and submits. It's graded against a
reference migration on a copy the agent can't reach (ATTACH and file functions are blocked).
Reference policy 1.0, no-op 0, five wrong answers 0 or 0.667, replayed answer from another
seed 0. Passes `openenv validate` and all 6 runtime server checks.

## Run it

```bash
pip install harbor                      # needs Docker running
cd terminal-bench-tasks
harbor lint latency-report billing-dst-fix sqlite-dedupe-migration
harbor run -p latency-report -a oracle  # expect Mean 1.000
harbor run -p latency-report -a nop     # expect Mean 0.000
cd .. && author-tools/canary.sh latency-report canaries/latency-report/no_tz.py report.py

cd openenv/sql_dedupe_env
pip install -e ".[dev]" && pytest -q tests
openenv validate .
```

`author-tools/` has the seeded generators for the hidden log sets and databases.

## Author

Shobhit Agnihotri, IIT Madras BS student. GitHub: [shobhitagnihotri69](https://github.com/shobhitagnihotri69).
Custom tasks to your spec and format (Harbor, OpenEnv, verifiers, or your own) are available as a paid trial.
