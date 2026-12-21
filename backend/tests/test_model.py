import numpy as np
import pytest

from app.core.calibration_metrics import ece, risk_coverage
from app.core.classifier import CompetenceModel
from app.core.schema import DecisionLog


def test_ece_zero_when_confidence_matches_accuracy():
    conf = np.array([0.8] * 10)
    correct = np.array([1.0] * 8 + [0.0] * 2)
    val, bins = ece(conf, correct)
    assert val == pytest.approx(0.0, abs=1e-9)
    assert sum(b["n"] for b in bins) == 10


def test_ece_detects_overconfidence():
    val, _ = ece(np.array([0.95] * 10), np.array([1.0] * 5 + [0.0] * 5))
    assert val == pytest.approx(0.45, abs=1e-6)


def test_risk_coverage_is_ordered_by_confidence():
    pts = risk_coverage(np.array([0.9, 0.2, 0.6]), np.array([1.0, 0.0, 1.0]))
    assert [p["coverage"] for p in pts] == pytest.approx([1 / 3, 2 / 3, 1.0], abs=1e-3)
    assert pts[1]["selective_accuracy"] == 1.0 and pts[2]["selective_accuracy"] == pytest.approx(2 / 3, abs=1e-3)


@pytest.mark.parametrize("grouped", [False, True])
def test_small_model_trains_and_predicts_distributions(synthetic, grouped):
    lab = [r for r in synthetic if r["gold_domain"]][:160]
    rows = [DecisionLog.model_validate({k: r[k] for k in DecisionLog.model_fields}).model_dump(mode="json") for r in lab]
    m = CompetenceModel(C=2.0, cv=3, calibration="auto").fit(
        rows, [r["gold_domain"] for r in lab], [r["gold_competence"] for r in lab],
        groups=[r["template_id"] for r in lab] if grouped else None)
    assert m.calibration_used_ == "sigmoid"
    preds = m.predict_many(rows[:10], alpha=0.7)
    for p in preds:
        assert abs(sum(p.p.values()) - 1) < 1e-9
        assert set(p.p) == {"ENG", "CRE", "MAN", "SHA"}
        comp = m.best_competence(p, max(p.p, key=p.p.get))
        assert comp.split("-")[0] == max(p.p, key=p.p.get)
    acc = np.mean([max(p.p, key=p.p.get) == r["gold_domain"] for p, r in zip(m.predict_many(rows), lab)])
    assert acc > 0.9  # in-sample sanity only; real evaluation is on the golden set


def test_offline_provider_gives_no_paraphraser(monkeypatch):
    from app.llm import provider
    monkeypatch.setenv("LLM_PROVIDER", "none")
    assert provider.get_paraphraser() is None and provider.is_offline()
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(provider, "setting", lambda name, default="": "gemini" if name == "LLM_PROVIDER" else "")
    assert provider.is_offline()


def test_startup_load_never_calls_the_llm(monkeypatch):
    """With a key configured, the 480-log demo load must not make one network call per log (it used to stall startup)."""
    from app.core import pipeline
    from app.core.store import Store
    calls = []
    engine = pipeline.load_engine(paraphraser=lambda text, lang: calls.append(lang) or text)
    monkeypatch.setattr(pipeline, "get_engine", lambda: engine)
    out = Store().load_synthetic()
    assert len(out.results) > 400 and calls == []
    # an interactive classification still goes through the paraphraser
    done = {r.log_id for r in out.results if r.status.value == "classified"}
    row = next(r for r in out.logs if r["log_id"] in done)
    engine.classify_records([row])
    assert sorted(calls) == ["de", "en"]
