#!/bin/bash
set -euo pipefail
cp "$(dirname "$0")/billing.py" /app/meter/meter/billing.py
cd /app/meter && python -m pytest -q
