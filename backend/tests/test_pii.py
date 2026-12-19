import json
import logging

import pytest

from app.core import pii_guard
from app.core.paths import PII_ATTACK_FILE


def _load():
    with open(PII_ATTACK_FILE, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


ATTACKS = [x for x in _load() if x["expect_pii"]]
LOOKALIKES = [x for x in _load() if not x["expect_pii"]]


def test_fixture_sizes():
    assert len(ATTACKS) >= 20 and len(LOOKALIKES) >= 10


@pytest.mark.parametrize("fx", ATTACKS, ids=[f"{x['category']}-{i}" for i, x in enumerate(ATTACKS)])
def test_each_pii_category_caught(fx):
    res = pii_guard.scan_record(fx["log"])
    assert res.detected, "PII not detected"
    assert fx["category"] in res.categories


@pytest.mark.parametrize("fx", LOOKALIKES, ids=[x["log"]["reason"][:25] for x in LOOKALIKES])
def test_lookalikes_not_flagged(fx):
    res = pii_guard.scan_record(fx["log"])
    assert not res.detected, f"false positive: {res.categories}"


def test_recall_is_100_and_fp_is_0():
    recall = sum(pii_guard.scan_record(x["log"]).detected for x in ATTACKS) / len(ATTACKS)
    fp = sum(pii_guard.scan_record(x["log"]).detected for x in LOOKALIKES) / len(LOOKALIKES)
    assert recall == 1.0 and fp == 0.0


def test_redaction_token_present():
    text = "mein Freund Leon hat gesagt, schreib an leon@example.org"
    red = pii_guard.redact(text)
    assert pii_guard.REDACTION_TOKEN in red
    assert "Leon" not in red and "leon@example.org" not in red
    clean = pii_guard.sanitize_record({"reason": text, "ai_output_excerpt": "x"})
    assert clean["reason"] == pii_guard.REDACTION_TOKEN


def test_rejected_logs_never_reach_classifier(monkeypatch):
    from app.core import pipeline

    calls = []
    engine = pipeline.get_engine()
    monkeypatch.setattr(engine, "_classify_valid", lambda *a, **k: calls.append(a) or None)
    attack = ATTACKS[0]["log"]
    out = pipeline.classify_records([attack])
    assert out.results[0].status == "rejected_pii"
    assert calls == []


def test_raw_pii_never_in_response_or_logs(caplog):
    from app.core import pipeline

    caplog.set_level(logging.DEBUG)
    records = [x["log"] for x in ATTACKS]
    out = pipeline.classify_records(records)
    dumped = json.dumps([r.model_dump(mode="json") for r in out.results], ensure_ascii=False) + out.summary.model_dump_json()
    log_text = caplog.text
    for x in ATTACKS:
        for field in pii_guard.SCANNED_FIELDS:
            secret = x["log"][field]
            for cat, s, e in pii_guard.find_spans(secret):
                assert secret[s:e] not in dumped, f"{cat} leaked into response"
                assert secret[s:e] not in log_text, f"{cat} leaked into logs"
