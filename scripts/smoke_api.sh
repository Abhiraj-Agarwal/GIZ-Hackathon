#!/usr/bin/env sh
# Curl-equivalent smoke test of every endpoint against a running server.
# Usage: scripts/smoke_api.sh [base_url]
set -e
cd "$(dirname "$0")/.."
PY=python; [ -x .venv/bin/python ] && PY=.venv/bin/python; [ -x .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe
exec "$PY" scripts/smoke_api.py "${1:-http://127.0.0.1:8000}"
