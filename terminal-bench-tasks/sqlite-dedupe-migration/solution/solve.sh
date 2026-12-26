#!/bin/bash
set -euo pipefail
cp "$(dirname "$0")/migrate.py" /app/migrate.py
cp /app/app.db /tmp/try.db && python3 /app/migrate.py /tmp/try.db && python3 /app/migrate.py /tmp/try.db
