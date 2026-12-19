"""Build GIZ2027_Abhiraj_Agarwal_ChI.zip from the git-tracked tree (so .env, _reference/, node_modules/, venvs and
caches can never slip in), plus a defensive exclusion list and a secret scan of every packaged file.

    python scripts/package_zip.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "GIZ2027_Abhiraj_Agarwal_ChI"
ZIP = ROOT / f"{NAME}.zip"
EXCLUDE = re.compile(r"(^|/)(\.env$|\.env\.(?!example)|_reference/|node_modules/|\.venv/|venv/|__pycache__/|\.pytest_cache/|"
                     r"\.git/|backend/var/|test-results/|playwright-report/|_cleanroom/|.*\.zip$|.*\.sqlite3$)")
SECRETS = re.compile(rb"(sk-[A-Za-z0-9_\-]{20,}|sk-ant-[A-Za-z0-9_\-]{10,}|AIza[0-9A-Za-z_\-]{30,}|gsk_[A-Za-z0-9]{20,})")


def tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return sorted(p for p in out.decode("utf-8").split("\0") if p)


def main() -> None:
    files = [f for f in tracked() if not EXCLUDE.search(f) and (ROOT / f).is_file()]
    required = ["README.md", "Makefile", "tasks.py", ".env.example", "requirements.txt", "backend/models/classifier.joblib",
                "frontend/dist/index.html", "frontend/dist/app/index.html", "docs/report/report.pdf", "docs/slides/deck.pptx", "docs/demo/DEMO_SCRIPT.md",
                "backend/data/synthetic/decision_logs.jsonl", "reports/metrics/metrics.json"]
    missing = [r for r in required if r not in files]
    if missing:
        sys.exit(f"missing required files (commit them first): {missing}")
    leaks = []
    for f in files:
        if SECRETS.search((ROOT / f).read_bytes()):
            leaks.append(f)
    if leaks:
        sys.exit(f"possible secrets in: {leaks}")
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            z.write(ROOT / f, f"{NAME}/{f}")
    listing = ROOT / "reports" / "zip_listing.txt"
    with zipfile.ZipFile(ZIP) as z:
        infos = z.infolist()
        listing.write_text("\n".join(f"{i.file_size:>10}  {i.filename}" for i in infos) + "\n", encoding="utf-8", newline="\n")
        names = [i.filename for i in infos]
    assert not any(EXCLUDE.search(n.split("/", 1)[1]) for n in names), "excluded path in zip"
    print(f"{ZIP.name}: {len(names)} files, {ZIP.stat().st_size / 1e6:.2f} MB; secret scan clean; listing -> {listing.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
