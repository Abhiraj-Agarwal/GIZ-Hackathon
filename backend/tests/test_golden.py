"""Golden-set regression guards. The floor is the real measured value minus 0.05
(measured 0.90 selective accuracy at 0.75 coverage on 2026-12-19, see reports/metrics/summary.md)."""
import pytest

from app.core import grounding, pipeline
from app.core.schema import DecisionLog

GOLDEN_SELECTIVE_FLOOR = 0.85
GOLDEN_COVERAGE_FLOOR = 0.65


def _strip(r):
    return {k: r[k] for k in DecisionLog.model_fields}


@pytest.fixture(scope="module")
def scored(golden):
    out = pipeline.get_engine().classify_records([_strip(r) for r in golden])
    res = {r.log_id: r for r in out.results}
    return [(g, res[g["log_id"]]) for g in golden]


def test_golden_selective_accuracy_floor(scored):
    lab = [(g, r) for g, r in scored if g["gold_domain"]]
    cls = [(g, r) for g, r in lab if r.status == "classified"]
    ok = sum(r.primary_domain == g["gold_domain"] or r.primary_domain in g["gold_alt_domains"] for g, r in cls)
    assert ok / len(cls) >= GOLDEN_SELECTIVE_FLOOR
    assert len(cls) / len(lab) >= GOLDEN_COVERAGE_FLOOR


def test_should_abstain_items_abstain_or_flag(scored):
    for g, r in scored:
        if g["should_abstain"]:
            assert r.status == "abstained" or r.flags, g["log_id"]
        for f in g["should_flag"]:
            assert f in r.flags, (g["log_id"], f)


def test_golden_grounding_100(scored):
    for g, r in scored:
        log = _strip(g)
        assert grounding.validate_evidence(log, r.rationale.evidence, r.competence_id).ok
        assert grounding.validate_rationale_text(r.rationale.text_de + r.rationale.text_en, r.rationale.evidence).ok


def test_probs_are_a_distribution(scored):
    for _, r in scored:
        assert abs(sum(r.domain_probs.values()) - 1) <= 1e-6
        assert all(0 <= p <= 1 for p in r.domain_probs.values())
        assert r.confidence == pytest.approx(max(r.domain_probs.values()))
