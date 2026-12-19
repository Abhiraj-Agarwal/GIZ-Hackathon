import pytest

from app.core import pipeline
from app.core.schema import Flag


@pytest.mark.parametrize("reason,lang", [("sieht gut aus", "de"), ("passt", "de"), ("", "de"), ("looks good", "en"),
                                         ("yeah fine", "en"), ("jo passt", "de")])
def test_canonical_blind_acceptance_flagged(valid_log, reason, lang):
    valid_log.update(decision="accept", reason=reason, lang=lang, verification_actions=[], decision_time_bucket="<10s",
                     self_confidence=5)
    res = pipeline.get_engine().classify_records([valid_log]).results[0]
    assert Flag.BLIND_ACCEPTANCE in res.flags
    assert res.status == "abstained"  # blind acceptance is a missing-ENG-3 signal, never a domain label


def test_accept_with_real_reason_not_flagged(valid_log):
    valid_log.update(decision="accept", reason="I compared it with the encyclopedia and the facts matched",
                     verification_actions=["checked_source"], decision_time_bucket="<10s")
    res = pipeline.get_engine().classify_records([valid_log]).results[0]
    assert Flag.BLIND_ACCEPTANCE not in res.flags


def test_fast_accept_with_verification_not_flagged(valid_log):
    valid_log.update(decision="accept", reason="ok", verification_actions=["checked_source"], decision_time_bucket="<10s")
    res = pipeline.get_engine().classify_records([valid_log]).results[0]
    assert Flag.BLIND_ACCEPTANCE not in res.flags


def test_overconfident_reject_flagged(valid_log):
    valid_log.update(decision="reject", reason="", self_confidence=5, verification_actions=["none"])
    res = pipeline.get_engine().classify_records([valid_log]).results[0]
    assert Flag.OVERCONFIDENT_REJECT in res.flags
    valid_log.update(self_confidence=3)
    res = pipeline.get_engine().classify_records([valid_log]).results[0]
    assert Flag.OVERCONFIDENT_REJECT not in res.flags
