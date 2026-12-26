# OpenEnv contribution

`sql_dedupe_env/` is a SQL tool-use environment prepared as a contribution to
[meta-pytorch/OpenEnv](https://github.com/meta-pytorch/OpenEnv). The patch adds it under
`envs/sql_dedupe_env`, with tests in `tests/envs/test_sql_dedupe_environment.py` and the
docs card and toctree entry.

Checks run: 18 tests pass, `openenv validate` OK, runtime validation 6 of 6, repo lint and
docs sync pass.
