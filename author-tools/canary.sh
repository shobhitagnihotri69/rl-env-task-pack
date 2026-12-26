#!/bin/bash
# Score one wrong answer: run the task's oracle with a canary file in place of its solution file.
# Usage: author-tools/canary.sh <task> <canary-file> <solution-file-name>
#   e.g. author-tools/canary.sh latency-report canaries/latency-report/no_tz.py report.py
set -euo pipefail
task=$1; file=$(realpath "$2"); name=$3
root=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
cp -r "$root/terminal-bench-tasks/$task" "$work/$task"
cp "$file" "$work/$task/solution/$name"
harbor run -p "$work/$task" -a oracle -o "$work/jobs" >/dev/null
echo "$task $(basename "$file"): reward $(cat "$work"/jobs/*/"$task"__*/verifier/reward.txt)"
