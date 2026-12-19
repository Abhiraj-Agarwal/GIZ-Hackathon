#!/usr/bin/env sh
# Build GIZ2027_Abhiraj_Agarwal_ChI.zip (git-tracked files only, secrets scanned).
set -e
cd "$(dirname "$0")/.."
PY=python; [ -x .venv/bin/python ] && PY=.venv/bin/python; [ -x .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe
exec "$PY" scripts/package_zip.py
