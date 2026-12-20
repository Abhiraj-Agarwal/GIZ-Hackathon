"""Classify a file of decision logs offline: no server, no network, no key.

    python tasks.py classify <logs.csv|logs.jsonl> [--out <dir>]
    (or, from backend/:  python scripts/classify.py <file> [--out <dir>])

Writes, into --out (default reports/classify/<file stem>/):
  results.jsonl              one line per input row: domain or abstention, reasons, flags, grounded rationale
                             (DE + EN), evidence spans and the per-result transparency label. Rows with personal
                             data appear only as status "rejected_pii" with the category names - never the text.
  class_summary.json         per class: the same k-anonymous aggregates and next-lesson tips as the dashboard.
  transparency_label.json    the system transparency label (EU AI Act Art. 50).
  transparency_label_de.md / transparency_label_en.md

It uses exactly the engine, parser, aggregation, tips and label code that the API uses.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core import aggregate, framework, io, pipeline, tips, transparency  # noqa: E402
from app.core.config import load_thresholds  # noqa: E402


def run(path: Path, out_dir: Path) -> dict:
    records = io.parse(path.read_bytes(), filename=path.name)
    engine = pipeline.get_engine()
    batch = engine.classify_records(records)
    k = load_thresholds().k_min_group
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(out_dir / "results.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in batch.results:
            fh.write(r.model_dump_json() + "\n")

    by_id = {lg["log_id"]: lg for lg in batch.logs}
    pairs = [(by_id[r.log_id], r) for r in batch.results if r.log_id in by_id]
    classes = {}
    for code in sorted({lg["class_code"] for lg, _ in pairs}):
        s = aggregate.summary(pairs, code, None, k, pii_rejections=engine.pii_rejections.get(code, 0))
        metrics = aggregate.tip_metrics(pairs, code, None, k)
        shares = {d: (None if metrics[f"share_{d}"].get("suppressed") else metrics[f"share_{d}"]["value"])
                  for d in framework.DOMAINS}
        classes[code] = {"summary": s, "next_lesson_tips": tips.evaluate(metrics, aggregate.grade_band(pairs, code), shares)}
    (out_dir / "class_summary.json").write_text(json.dumps({"k_min_group": k, "classes": classes}, ensure_ascii=False, indent=2),
                                                encoding="utf-8", newline="\n")

    label = engine._label("system", "not_applicable")
    (out_dir / "transparency_label.json").write_text(label.model_dump_json(indent=2), encoding="utf-8", newline="\n")
    for lang in ("de", "en"):
        (out_dir / f"transparency_label_{lang}.md").write_text(transparency.to_markdown(label, lang), encoding="utf-8", newline="\n")

    status = Counter(str(r.status).split(".")[-1] for r in batch.results)
    by_domain = Counter(r.primary_domain for r in batch.results if str(r.status).endswith("classified"))
    return {"rows": len(records), "status": dict(status), "by_domain": dict(by_domain), "invalid": batch.summary.n_invalid,
            "classes": list(classes), "out": str(out_dir)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Classify decision logs offline (results, class summary, transparency label).")
    ap.add_argument("file", type=Path, help="CSV or JSONL export of decision logs")
    ap.add_argument("--out", type=Path, default=None, help="output folder (default reports/classify/<file stem>)")
    a = ap.parse_args(argv)
    if not a.file.exists():
        ap.error(f"no such file: {a.file}")
    out = a.out or ROOT / "reports" / "classify" / a.file.stem
    s = run(a.file, out)
    st = s["status"]
    print(f"{s['rows']} rows read · {st.get('rejected_pii', 0)} dropped for personal data · {s['invalid']} invalid")
    print(f"{st.get('classified', 0)} sorted · {st.get('abstained', 0)} left to the teacher")
    if s["by_domain"]:
        print("sorted by domain: " + ", ".join(f"{d} {n}" for d, n in sorted(s["by_domain"].items())))
    print(f"classes: {', '.join(s['classes']) or '-'}")
    print(f"written to {s['out']}: results.jsonl, class_summary.json, transparency_label.json, transparency_label_de/en.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
