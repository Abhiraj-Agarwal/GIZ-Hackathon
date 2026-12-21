#!/usr/bin/env python
"""Cross-platform task runner. `make <target>` delegates here, so Windows
machines without GNU make can run `python tasks.py <target>` directly.

Targets: setup data train eval figures test build demo smoke docs check package cleanroom all
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = ROOT / ".venv"


def venv_python() -> str:
    win = VENV / "Scripts" / "python.exe"
    nix = VENV / "bin" / "python"
    if win.exists():
        return str(win)
    if nix.exists():
        return str(nix)
    return sys.executable


def run(cmd: list[str], cwd: Path = ROOT, env: dict | None = None) -> None:
    print(f"$ {' '.join(cmd)}  (cwd={cwd.relative_to(ROOT) if cwd != ROOT else '.'})", flush=True)
    full_env = {**os.environ, **(env or {})}
    full_env.setdefault("PYTHONPATH", str(BACKEND))
    full_env.setdefault("PYTHONIOENCODING", "utf-8")
    rc = subprocess.call(cmd, cwd=cwd, env=full_env, shell=False)
    if rc != 0:
        sys.exit(rc)


def npm() -> str:
    exe = shutil.which("npm.cmd") or shutil.which("npm")
    if not exe:
        sys.exit("npm not found: install Node 20+ to build the frontend")
    return exe


def setup() -> None:
    if not VENV.exists():
        run([sys.executable, "-m", "venv", str(VENV)])
    py = venv_python()
    run([py, "-m", "pip", "install", "-q", "--upgrade", "pip"])
    run([py, "-m", "pip", "install", "-q", "-r", "requirements-dev.txt"])
    # the built UI ships in frontend/dist (site at /, dashboard in dist/app); build only when missing (needs Node 20+)
    if not (FRONTEND / "dist" / "app" / "index.html").exists():
        build()
    run([py, "-c", "import app.core.framework as f; assert len(f.load())==19; print('framework OK: 19 competences')"], cwd=BACKEND)


def data() -> None:
    run([venv_python(), "scripts/generate_synthetic.py", "--seed", "2027", "--n", "480"], cwd=BACKEND)


def train() -> None:
    run([venv_python(), "scripts/train.py"], cwd=BACKEND)


def evaluate() -> None:
    run([venv_python(), "scripts/evaluate.py"], cwd=BACKEND)
    figures()


def figures() -> None:
    run([venv_python(), "scripts/make_figures.py"], cwd=BACKEND)


def test() -> None:
    run([venv_python(), "-m", "pytest", "-q"], cwd=BACKEND)


def build() -> None:
    if not (FRONTEND / "node_modules").exists():
        run([npm(), "ci", "--no-audit", "--no-fund"], cwd=FRONTEND)
    run([npm(), "run", "build"], cwd=FRONTEND)


def env_value(name: str, default: str) -> str:
    """Environment first, then .env (comments stripped), like the backend's settings loader."""
    if name in os.environ:
        return os.environ[name]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, _, value = line.split("#", 1)[0].partition("=")
            if key.strip() == name and value.strip():
                return value.strip()
    return default


def demo() -> None:
    if not (ROOT / "backend" / "models" / "classifier.joblib").exists():
        train()
    port = env_value("PORT", "8000")
    print(f"\n  KI-Kompetenz-Navigator -> http://localhost:{port}\n", flush=True)
    run([venv_python(), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", port], cwd=BACKEND)


def smoke() -> None:
    run([venv_python(), "scripts/smoke_api.py"])


def docs() -> None:
    py = venv_python()
    run([py, "../scripts/build_report.py"], cwd=BACKEND)
    run([py, "../scripts/build_slides.py"], cwd=BACKEND)
    run([py, "../scripts/check_numbers.py"], cwd=BACKEND)


def check() -> None:
    run([venv_python(), "../scripts/check_numbers.py"], cwd=BACKEND)


def package() -> None:
    run([venv_python(), "scripts/package_zip.py"])


def cleanroom() -> None:
    run([venv_python(), "scripts/cleanroom.py"])


def classify(args: list[str]) -> None:
    """python tasks.py classify <logs.csv|jsonl> [--out dir]: offline results, class summary, transparency label."""
    run([venv_python(), "backend/scripts/classify.py", *[str(Path(a).resolve()) if Path(a).exists() else a for a in args]])


def all_() -> None:
    data(); train(); evaluate(); test(); build()


TARGETS = {
    "setup": setup, "data": data, "train": train, "eval": evaluate, "figures": figures,
    "test": test, "build": build, "demo": demo, "smoke": smoke, "docs": docs,
    "check": check, "package": package, "cleanroom": cleanroom, "all": all_,
}

if __name__ == "__main__":
    if sys.argv[1:2] == ["classify"]:  # takes a file argument, unlike the other targets
        classify(sys.argv[2:])
        sys.exit(0)
    names = sys.argv[1:] or ["all"]
    for n in names:
        if n not in TARGETS:
            sys.exit(f"unknown target {n!r}; choose from {', '.join(TARGETS)}")
        TARGETS[n]()
