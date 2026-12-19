import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from app.core import framework, pii_guard
from app.core.paths import BACKEND_DIR, SYNTHETIC_FILE
from app.core.schema import LabeledLog

SCRIPT = BACKEND_DIR / "scripts" / "generate_synthetic.py"


def _gen(tmp: Path) -> str:
    subprocess.run([sys.executable, str(SCRIPT), "--seed", "2027", "--n", "240", "--out", str(tmp), "--quiet"],
                   check=True, capture_output=True, cwd=BACKEND_DIR)
    return hashlib.sha256(tmp.read_bytes()).hexdigest()


def test_deterministic_hash_for_seed_2027(tmp_path):
    a = _gen(tmp_path / "a.jsonl")
    b = _gen(tmp_path / "b.jsonl")
    assert a == b
    assert a == hashlib.sha256(SYNTHETIC_FILE.read_bytes()).hexdigest(), "committed data differs from seed 2027 output"


def test_size_and_composition(synthetic):
    assert len(synthetic) >= 160
    edge = Counter(r["edge_case"] for r in synthetic)
    clear_by_domain = Counter(r["gold_domain"] for r in synthetic if r["edge_case"] is None)
    assert all(clear_by_domain[d] >= 28 for d in framework.DOMAINS)
    assert edge["ambiguous"] >= 20 and edge["blind_acceptance"] >= 15
    assert edge["overconfident_reject"] >= 5 and edge["empty_reason"] >= 5 and edge["off_topic"] >= 5
    langs = Counter(r["lang"] for r in synthetic)
    assert 0.4 <= langs["de"] / len(synthetic) <= 0.6
    assert {r["grade_band"] for r in synthetic} == {"5-6", "7-8", "9-10", "11-13"}
    cells = Counter((r["class_code"], r["iso_week"]) for r in synthetic)
    assert len({c for c, _ in cells}) >= 3 and len({w for _, w in cells}) >= 4
    assert any(n < 5 for n in cells.values()), "need one sparse class-week cell for the k-anonymity demo"
    for r in synthetic:
        LabeledLog.model_validate(r)
        assert not pii_guard.scan_record(r).detected


def test_every_competence_has_three_examples(synthetic):
    counts = Counter(r["gold_competence"] for r in synthetic if r["gold_competence"])
    for cid in framework.competence_ids():
        assert counts[cid] >= 3, cid


def test_framework_has_19_competences_and_final_names():
    assert len(framework.load()) == 19
    assert framework.domain_name("SHA", "en") == "Shape AI"
    assert framework.resolve_domain("designing_ai") == "SHA"
    meta = framework.meta()
    assert meta["source_url"].startswith("https://ailiteracyframework.org")
    json.dumps(meta)
