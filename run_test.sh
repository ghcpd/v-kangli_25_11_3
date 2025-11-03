#!/usr/bin/env bash
set -euo pipefail

if [ ! -f "requirements.txt" ]; then
  echo "[run_test.sh] requirements.txt not found" >&2
  exit 1
fi

python -m pytest -q "$@"
