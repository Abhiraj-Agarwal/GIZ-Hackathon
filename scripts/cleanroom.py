"""Clean-room check: unzip the submission into a fresh folder outside the repo, create a NEW venv, then run
setup -> data -> train -> test -> demo (start server, probe /api/health and /, stop). Log -> reports/cleanroom_log.txt.

    python scripts/cleanroom.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "GIZ2027_Abhiraj_Agarwal_ChI.zip"
DEST = Path(tempfile.gettempdir()) / "giz_cleanroom"
LOG = ROOT / "reports" / "cleanroom_log.txt"
lines: list[str] = []


def log(s: str) -> None:
    print(s, flush=True)
    lines.append(s)


def step(cmd: list[str], cwd: Path, env: dict) -> None:
    t0 = time.time()
    log(f"$ {' '.join(cmd)}")
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = (p.stdout + p.stderr).strip().splitlines()[-6:]
    for t in tail:
        log(f"    {t}")
    log(f"    -> exit {p.returncode} in {time.time() - t0:.1f}s")
    if p.returncode != 0:
        LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
        sys.exit(p.returncode)


def main() -> None:
    if not ZIP.exists():
        sys.exit("build the zip first: python tasks.py package")
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    with zipfile.ZipFile(ZIP) as z:
        z.extractall(DEST)
    root = DEST / "GIZ2027_Abhiraj_Agarwal_ChI"
    log(f"unzipped {ZIP.name} ({ZIP.stat().st_size / 1e6:.2f} MB) -> {root}")
    log(f"contains .env: {(root / '.env').exists()} · _reference: {(root / '_reference').exists()} · node_modules: {(root / 'frontend' / 'node_modules').exists()}")
    env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY") and k not in ("PYTHONPATH", "VIRTUAL_ENV")}
    env.update(LLM_PROVIDER="none", PYTHONIOENCODING="utf-8", PORT="8077")
    py = sys.executable
    for target in ("setup", "data", "train", "test"):
        step([py, "tasks.py", target], root, env)
    vpy = str(root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    log("$ python tasks.py demo   (background, port 8077)")
    srv = subprocess.Popen([vpy, "-m", "uvicorn", "app.main:app", "--port", "8077"], cwd=root / "backend", env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t0 = time.time()
        for _ in range(120):
            try:
                with urllib.request.urlopen("http://127.0.0.1:8077/api/health", timeout=2) as r:
                    health = r.read().decode()
                break
            except Exception:
                time.sleep(0.5)
        else:
            log("    server did not start"); sys.exit(1)
        log(f"    cold start to healthy: {time.time() - t0:.1f}s")
        log(f"    /api/health -> {health}")
        with urllib.request.urlopen("http://127.0.0.1:8077/", timeout=5) as r:
            html = r.read().decode()
        log(f"    / -> {r.status}, product site served: {'href=\"/app/\"' in html}")
        with urllib.request.urlopen("http://127.0.0.1:8077/app/", timeout=5) as r:
            html = r.read().decode()
        log(f"    /app/ -> {r.status}, dashboard served: {'<div id=\"root\">' in html}")
    finally:
        srv.terminate()
        srv.wait(timeout=10)
    log("CLEAN-ROOM: ALL STEPS PASSED")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
