"""The offline classify command: file in, results + class summary + transparency label out, no server."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "docs" / "demo" / "demo_upload.csv"


def _cli():
    spec = importlib.util.spec_from_file_location("classify_cli", ROOT / "backend" / "scripts" / "classify.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_classify_cli_writes_every_output(tmp_path):
    s = _cli().run(DEMO, tmp_path)
    for name in ("results.jsonl", "class_summary.json", "transparency_label.json", "transparency_label_de.md", "transparency_label_en.md"):
        assert (tmp_path / name).stat().st_size > 0, name
    results = [json.loads(x) for x in (tmp_path / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(results) == s["rows"]
    for r in results:
        assert r["status"] in ("classified", "abstained", "rejected_pii")
        if r["status"] == "classified":
            assert r["primary_domain"] and r["rationale"]["evidence"]  # every sorted log is grounded
        if r["status"] == "abstained":
            assert r["abstain_reasons"]  # every abstention says why
        assert r["transparency_label"]["prohibited_uses"]
    label = json.loads((tmp_path / "transparency_label.json").read_text(encoding="utf-8"))
    assert label["is_automated"] is True and label["prohibited_uses"]["en"]


def test_classify_cli_drops_personal_data_without_a_trace(tmp_path):
    _cli().run(DEMO, tmp_path)
    blob = "".join(p.read_text(encoding="utf-8") for p in tmp_path.iterdir())
    results = [json.loads(x) for x in (tmp_path / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    pii = [r for r in results if r["status"] == "rejected_pii"]
    assert len(pii) == 2 and all(not r["rationale"]["evidence"] for r in pii)
    assert "Jonas" not in blob and "mia.k2013@gmail.com" not in blob


def test_classify_cli_summary_is_k_anonymous(tmp_path):
    _cli().run(DEMO, tmp_path)
    data = json.loads((tmp_path / "class_summary.json").read_text(encoding="utf-8"))
    k = data["k_min_group"]

    def cells(x):
        if isinstance(x, dict):
            if "n" in x and isinstance(x["n"], int) and not x.get("suppressed"):
                yield x
            for v in x.values():
                yield from cells(v)
        elif isinstance(x, list):
            for v in x:
                yield from cells(v)

    shown = list(cells(data["classes"]))
    assert shown, "summary should show some counts"
    assert all(c["n"] == 0 or c["n"] >= k for c in shown), [c for c in shown if 0 < c["n"] < k]
