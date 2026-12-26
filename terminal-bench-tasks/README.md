# SWE ops taskset (Harbor / Terminal-Bench 2.0 format)

Three terminal tasks from real backend and SRE work, each with a hidden verifier in a
separate container. Format: `task.toml`, `instruction.md`, `environment/Dockerfile`,
`solution/solve.sh`, `tests/test.sh` writing `/logs/verifier/reward.txt`. HUD can import
these with `hud harbor import`.

| Task | What the agent does | How it's graded |
|---|---|---|
| latency-report | Writes a reusable report script over rotated, gzipped, mixed-offset gateway logs (p95 by nearest rank, error rates, endpoint normalisation) | Runs the script on 2 hidden log sets; 8 field checks |
| billing-dst-fix | Fixes 3 invoice bugs: daylight saving days, exact cents with half-up rounding, duplicate webhook events | Gates (old tests, format, stdlib only), then 9 hidden target tests |
| sqlite-dedupe-migration | Writes an all-or-nothing, re-runnable SQLite migration that merges duplicate accounts and adds a unique email index | Runs on 2 hidden databases; gates on users and orders, then index, addresses, re-run and rollback checks |

## Reward checks (run with `harbor run -a oracle` and `-a nop`, Docker)

| Run | latency-report | billing-dst-fix | sqlite-dedupe-migration |
|---|---|---|---|
| Reference solution | 1.0 | 1.0 | 1.0 |
| Do nothing | 0 | 0 | 0 |
| Wrong answers (see ../swe-ops-taskset-canaries) | 0 to 0.75 | 0 to 0.89 | 0 to 0.86 |
| Hard-coded sample answer | 0 | n/a | n/a |

Wrong answers tried: no time-zone conversion, linear-interpolation p95, skipping .gz files,
counting /healthz, hard-coded output; fixing only time zones, banker's rounding,
de-duplicating on (id, ts), importing pytz; no whitespace strip, not moving orders, no
address clean-up, no transaction, not re-runnable.

Not measured yet: pass rate of a frontier agent. Run one with your own key, for example
`harbor run -p swe-ops-taskset/latency-report -a claude-code -m <model>`, a few times per task.

`harbor lint` passes on all three tasks.
