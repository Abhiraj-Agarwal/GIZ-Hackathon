import re

import pytest
from fastapi.testclient import TestClient

from app.core import aggregate, tips


@pytest.fixture(scope="module")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


def _walk_cells(obj):
    if isinstance(obj, dict):
        if "n" in obj and set(obj) <= {"n", "share", "value"}:
            yield obj
        for v in obj.values():
            yield from _walk_cells(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_cells(v)


def test_small_cell_is_suppressed(client):
    s = client.get("/api/classes/9C-2027/summary", params={"week": "2026-W47"}).json()
    assert s["n_logs"] == {"suppressed": True}
    assert s["blind_acceptance_rate"] == {"suppressed": True}
    for d in s["domains"].values():  # complementary + inherited suppression: no visible zeros anywhere
        assert d["count"] == {"suppressed": True}
        assert all(c == {"suppressed": True} for c in d["decision_mix"].values())
    assert all(c == {"suppressed": True} for c in s["abstention_by_reason"].values())
    assert len(s["competence_strip"]) == 19 and all("n" not in c for c in s["competence_strip"])


def test_no_visible_count_cell_below_k(client):
    for code in [c["class_code"] for c in client.get("/api/classes").json()["classes"]]:
        s = client.get(f"/api/classes/{code}/summary").json()
        k = s["k_min_group"]
        for cell in _walk_cells(s):
            if "value" not in cell:  # count cells: 0 or >= k
                assert cell["n"] == 0 or cell["n"] >= k, (code, cell)
            else:  # rate cells: denominator >= k
                assert cell["n"] >= k


def test_count_and_rate_cell_rules():
    assert aggregate.count_cell(3, 5) == {"suppressed": True}
    assert aggregate.count_cell(0, 5) == {"n": 0}
    assert aggregate.count_cell(7, 5, 20) == {"n": 7, "share": 0.35}
    assert aggregate.rate_cell(1, 4, 5) == {"suppressed": True}
    # complementary suppression: a zero inside a group of 1..k-1 logs is hidden too
    assert aggregate.count_cell(0, 5, 4) == {"suppressed": True}
    assert aggregate.count_cell(0, 5, 0) == {"n": 0, "share": None}


def test_tips_never_fire_on_suppressed_cells():
    metrics = {name: {"suppressed": True} for name in
               ["blind_acceptance_rate", "abstention_rate", "overconfident_reject_rate", "no_verification_rate",
                "reject_without_reason_rate", "share_ENG", "share_CRE", "share_MAN", "share_SHA", "cre_low_edit_share",
                "man1_share_on_essays", "eng5_share_on_images", "sha2_share"]}
    out = tips.evaluate(metrics)
    assert len(out) == 1 and out[0]["id"] == "keep_going" and out[0]["fired"] is False
    # the same metric unsuppressed with a high value fires
    metrics["blind_acceptance_rate"] = {"value": 0.4, "n": 40}
    out = tips.evaluate(metrics)
    assert out[0]["id"] == "blind_acceptance_three_sources" and "40%" in out[0]["why"]["en"] and "n=40" in out[0]["why"]["en"]


def test_tips_cite_competence_and_metric(client):
    t = client.get("/api/classes/8A-2027/tips").json()["tips"]
    assert 1 <= len(t) <= 3
    for tip in t:
        assert re.fullmatch(r"(ENG|CRE|MAN|SHA)-\d", tip["competence_id"])
        assert tip["title"]["de"] and tip["title"]["en"] and tip["activity"]["de"] and tip["activity"]["en"]
        if tip["fired"]:
            assert f"n={tip['trigger']['n']}" in tip["why"]["en"]


FORBIDDEN = re.compile(r"(pupil|student|schueler|schüler|individual|person|^name$|first_name|last_name|full_name|birth|email)", re.I)


def test_openapi_has_no_per_pupil_surface(client):
    spec = client.get("/openapi.json").json()
    for path in spec["paths"]:
        assert not FORBIDDEN.search(path), path
        assert "{log_id}" not in path and "{pupil" not in path
    for name, schema in spec["components"]["schemas"].items():
        assert not FORBIDDEN.search(name), name
        for prop in schema.get("properties", {}):
            assert not FORBIDDEN.search(prop), f"{name}.{prop}"


def test_validation_queue_uses_ephemeral_ids(client):
    from app.core.store import STORE
    log_ids = {lg["log_id"] for lg, _ in STORE.pairs()}
    q = client.post("/api/validation/7B-2027/sample", params={"n": 10}).json()
    assert len(q["items"]) == 10
    for it in q["items"]:
        assert it["item_id"] not in log_ids
        assert set(it) == {"item_id", "reason", "decision", "ai_tool_type", "task_type"}
