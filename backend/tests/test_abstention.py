import shutil

from app.core import abstention, lexicon, pipeline
from app.core.config import load_thresholds
from app.core.paths import THRESHOLDS_FILE
from app.core.schema import AbstainReason

THR = load_thresholds()
LOG = {"reason": "I checked the textbook and the date was wrong", "verification_actions": ["checked_source"],
       "decision": "reject"}
HITS = lexicon.match(LOG["reason"])


def _probs(top: float) -> dict:
    rest = (1 - top) / 3
    return {"ENG": top, "CRE": rest, "MAN": rest, "SHA": rest}


def test_confidence_just_below_tau_is_low_confidence():
    p = _probs(THR.tau - 0.01)
    d = abstention.decide(LOG, p, p, p, HITS, THR)
    assert AbstainReason.LOW_CONFIDENCE in d.reasons


def test_confidence_just_above_tau_is_classified():
    p = _probs(THR.tau + 0.01)
    assert p["ENG"] - p["CRE"] >= THR.delta  # boundary test is only about tau
    d = abstention.decide(LOG, p, p, p, HITS, THR)
    assert d.reasons == []


def test_low_margin_sets_ambiguous():
    top = max(THR.tau + 0.01, 0.31)
    second = top - THR.delta / 2
    p = {"ENG": top, "SHA": second, "CRE": (1 - top - second) / 2, "MAN": (1 - top - second) / 2}
    d = abstention.decide(LOG, p, p, p, HITS, THR)
    assert AbstainReason.LOW_MARGIN in d.reasons
    assert d.ambiguous and d.second == "SHA"


def test_empty_reason_is_insufficient_evidence():
    log = {"reason": "", "verification_actions": [], "decision": "accept"}
    p = _probs(0.9)
    d = abstention.decide(log, p, p, p, [], THR)
    assert AbstainReason.INSUFFICIENT_EVIDENCE in d.reasons


def test_off_topic_is_out_of_scope():
    log = {"reason": "the football match yesterday was really exciting", "verification_actions": [], "decision": "accept"}
    p = _probs(0.9)
    d = abstention.decide(log, p, p, p, lexicon.match(log["reason"]), THR)
    assert AbstainReason.OUT_OF_SCOPE in d.reasons


def test_conflicting_signals():
    p_lr = {"ENG": 0.1, "CRE": 0.7, "MAN": 0.1, "SHA": 0.1}
    p_rules = {"ENG": 0.7, "CRE": 0.1, "MAN": 0.1, "SHA": 0.1}
    p = {"ENG": 0.45, "CRE": 0.35, "MAN": 0.1, "SHA": 0.1}
    d = abstention.decide(LOG, p, p_lr, p_rules, HITS, THR)
    assert AbstainReason.CONFLICTING_SIGNALS in d.reasons


def test_conflict_names_the_two_domains():
    """Rules say ENG, model says CRE: the log is ambiguous between exactly those two, and it still abstains."""
    p_lr = {"ENG": 0.1, "CRE": 0.7, "MAN": 0.1, "SHA": 0.1}
    p_rules = {"ENG": 0.7, "CRE": 0.1, "MAN": 0.1, "SHA": 0.1}
    p = {"ENG": 0.45, "CRE": 0.35, "MAN": 0.1, "SHA": 0.1}
    d = abstention.decide(LOG, p, p_lr, p_rules, HITS, THR)
    assert d.abstain and d.ambiguous
    assert (d.top, d.alt) == ("ENG", "CRE")


def test_agreeing_signals_are_not_ambiguous():
    p = _probs(0.9)
    d = abstention.decide(LOG, p, p, p, HITS, THR)
    assert not d.ambiguous and d.alt is None and d.reasons == []


def test_conflict_without_content_is_not_ambiguous():
    """A reason too short to hold evidence fits no domain, so it is never called ambiguous."""
    log = {"reason": "ok", "verification_actions": [], "decision": "accept"}
    p_lr = {"ENG": 0.1, "CRE": 0.7, "MAN": 0.1, "SHA": 0.1}
    p_rules = {"ENG": 0.7, "CRE": 0.1, "MAN": 0.1, "SHA": 0.1}
    p = {"ENG": 0.45, "CRE": 0.35, "MAN": 0.1, "SHA": 0.1}
    d = abstention.decide(log, p, p_lr, p_rules, HITS, THR)
    assert AbstainReason.INSUFFICIENT_EVIDENCE in d.reasons and not d.ambiguous


def test_config_is_wired(tmp_path, valid_log):
    """Changing tau in a thresholds file changes runtime behaviour of the real engine."""
    strict = tmp_path / "thresholds.yaml"
    shutil.copy(THRESHOLDS_FILE, strict)
    text = strict.read_text(encoding="utf-8")
    import re
    strict.write_text(re.sub(r"^tau:\s*[0-9.]+", "tau: 0.99", text, flags=re.M), encoding="utf-8")
    base = pipeline.get_engine()
    default = base.classify_records([valid_log]).results[0]
    strict_engine = pipeline.Engine(base.model, base.card, thresholds=load_thresholds(strict))
    strict_res = strict_engine.classify_records([valid_log]).results[0]
    assert default.status == "classified"
    assert strict_res.status == "abstained" and AbstainReason.LOW_CONFIDENCE in strict_res.abstain_reasons
    assert load_thresholds(strict).tau == 0.99


def test_bands_follow_thresholds():
    assert abstention.confidence_band(0.99, False, THR) == "high"
    assert abstention.confidence_band(THR.tau, False, THR) == "medium"
    assert abstention.confidence_band(THR.tau - 0.01, False, THR) == "low"
    assert abstention.confidence_band(0.99, True, THR) == "abstained"
