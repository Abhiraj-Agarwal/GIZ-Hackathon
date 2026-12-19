import pytest

from app.core import framework, grounding, pipeline, rationale
from app.core.schema import DecisionLog, Evidence


def _strip(r):
    return {k: r[k] for k in DecisionLog.model_fields}


@pytest.fixture(scope="module")
def results(request):
    from app.core.paths import GOLDEN_FILE, SYNTHETIC_FILE
    import json
    rows = []
    for p in (SYNTHETIC_FILE, GOLDEN_FILE):
        with open(p, encoding="utf-8") as fh:
            rows += [json.loads(x) for x in fh if x.strip()]
    out = pipeline.get_engine().classify_records([_strip(r) for r in rows])
    by_id = {r["log_id"]: _strip(r) for r in rows}
    return [(by_id[res.log_id], res) for res in out.results]


def test_every_span_equals_log_slice(results):
    n = 0
    for log, res in results:
        for ev in res.rationale.evidence:
            assert grounding.field_text(log, ev.field)[ev.start:ev.end] == ev.span
            n += 1
    assert n > 200


def test_every_competence_id_exists(results):
    valid = set(framework.competence_ids())
    for _, res in results:
        if res.competence_id is not None:
            assert res.competence_id in valid
        assert res.rationale.competence_ref in valid | {None}


def test_rationale_quotes_only_evidence_text(results):
    for _, res in results:
        for text in (res.rationale.text_de, res.rationale.text_en):
            rep = grounding.validate_rationale_text(text, res.rationale.evidence)
            assert rep.ok, rep.errors


def test_classified_has_evidence_and_abstained_has_reason(results):
    for _, res in results:
        if res.status == "classified":
            assert len(res.rationale.evidence) >= 1  # reason span or explicit structured-feature evidence
        if res.status == "abstained":
            assert res.abstain_reasons


EV = [Evidence(field="reason", span="checked the textbook", start=2, end=22, cue_id="cue_eng3_checked_en", weight=1.0)]
TEMPLATE = "Assigned to Engage with AI (ENG-3: Accept, revise or reject), confidence 91%. Evidence: \u201cchecked the textbook\u201d."


def _kw():
    return dict(domain="ENG", confidence=0.91, decision="reject", abstain_reasons=[], flags=[])


def test_fake_llm_paraphrase_with_invented_quote_falls_back():
    bad = lambda text, lang: 'The pupil (ENG-3) wrote "the AI is always wrong" and checked the textbook.'  # noqa: E731
    before = rationale.fallback_stats().get("template_fallback", 0)
    rat = rationale.make("classified", evidence=EV, competence_id="ENG-3", paraphraser=bad, **_kw())
    assert rat.generated_by == "template"
    assert "always wrong" not in rat.text_en
    assert rationale.fallback_stats()["template_fallback"] == before + 1


def test_paraphrase_missing_competence_id_rejected():
    rep = grounding.validate_paraphrase("The pupil checked a source, which shows good judgement.", TEMPLATE, EV, "ENG-3")
    assert not rep.ok and "competence id dropped" in rep.errors


def test_paraphrase_with_new_number_or_id_rejected():
    assert not grounding.validate_paraphrase("ENG-3 with 99% certainty.", TEMPLATE, EV, "ENG-3").ok
    assert not grounding.validate_paraphrase("ENG-3 and also SHA-2.", TEMPLATE, EV, "ENG-3").ok


def test_valid_paraphrase_accepted():
    good = lambda text, lang: "This reason fits ENG-3 (accept, revise or reject); the pupil \u201cchecked the textbook\u201d, confidence 91%."  # noqa: E731
    rat = rationale.make("classified", evidence=EV, competence_id="ENG-3", paraphraser=good, **_kw())
    assert rat.generated_by == "llm_validated"


def test_core_has_no_fastapi_imports():
    from app.core.paths import BACKEND_DIR
    for f in (BACKEND_DIR / "app" / "core").glob("*.py"):
        src = f.read_text(encoding="utf-8")
        assert "fastapi" not in src and "starlette" not in src, f.name
