#!/bin/bash
set -euo pipefail
cp "$(dirname "$0")/report.py" /app/report.py
python3 /app/report.py /app/logs 2026-12-18T09:10:00Z 2026-12-18T09:35:00Z > /dev/null
