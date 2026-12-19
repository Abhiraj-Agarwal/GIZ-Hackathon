"""Every percentage / decimal metric in the README, report, slides and demo script must match a value in
reports/metrics/metrics.json (or a documented protocol constant). Exit 1 on any unknown number.

    python scripts/check_numbers.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT / "reports" / "metrics" / "metrics.json").read_text(encoding="utf-8"))

# Protocol / design constants that are not measurements (documented in report §4 and config/thresholds.yaml).
PROTOCOL_PCT = {"0", "5", "30", "50", "60", "65", "80", "85", "100"}
PROTOCOL_DEC = {"0.6", "0.05", "0.1", "0.10", "0.75"}


SKIP = {"risk_coverage", "reliability_bins", "reliability_bins_raw_lr", "confusion_matrix", "failures"}  # curves are not quotable


def leaves(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in SKIP:
                yield from leaves(v)
    elif isinstance(x, list):
        for v in x:
            yield from leaves(v)
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield float(x)


ALLOWED_PCT, ALLOWED_DEC = set(PROTOCOL_PCT), set(PROTOCOL_DEC)
for v in leaves(M):
    if 0 <= v <= 1:
        for d in (0, 1):
            ALLOWED_PCT.add(f"{v * 100:.{d}f}")
    for d in (1, 2, 3, 4):
        ALLOWED_DEC.add(f"{v:.{d}f}")
    ALLOWED_DEC.add(str(v))

PCT = re.compile(r"(?<![\w.])(\d{1,3}(?:[.,]\d)?)\s?%")
DEC = re.compile(r"(?<![\w.\d-])(0\.\d{1,4})(?![\d%])")


def texts():
    for rel in ("README.md", "docs/report/report.md", "docs/slides/slides_outline.md", "docs/demo/DEMO_SCRIPT.md"):
        p = ROOT / rel
        if p.exists():
            yield rel, p.read_text(encoding="utf-8")
    deck = ROOT / "docs" / "slides" / "deck.pptx"
    if deck.exists():
        from pptx import Presentation
        prs = Presentation(str(deck))
        t = "\n".join(sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame)
        yield "docs/slides/deck.pptx", t
    pdf = ROOT / "docs" / "report" / "report.pdf"
    if pdf.exists():
        from pypdf import PdfReader
        yield "docs/report/report.pdf", "\n".join(pg.extract_text() or "" for pg in PdfReader(str(pdf)).pages)


def main() -> None:
    bad, n = [], 0
    for name, t in texts():
        t = re.sub(r"`[^`]*`", "", t)  # code spans (versions, hashes) are not metrics
        for m in PCT.finditer(t):
            n += 1
            val = m.group(1).replace(",", ".")
            if val not in ALLOWED_PCT:
                bad.append(f"{name}: {m.group(0)!r} … {t[max(0, m.start() - 40):m.end() + 10]!r}")
        for m in DEC.finditer(t):
            n += 1
            if m.group(1) not in ALLOWED_DEC:
                bad.append(f"{name}: {m.group(0)!r} … {t[max(0, m.start() - 40):m.end() + 10]!r}")
    print(f"checked {n} numbers")
    if bad:
        print("UNTRACEABLE NUMBERS:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print("all numbers trace to reports/metrics/metrics.json or documented protocol constants")


if __name__ == "__main__":
    main()
