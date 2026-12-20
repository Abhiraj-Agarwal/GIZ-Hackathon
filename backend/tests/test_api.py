import csv
import io
import json

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


def _row(valid_log, **kw):
    r = dict(valid_log)
    r.update(kw)
    return r


def test_classify_accepts_csv_and_jsonl(client, valid_log):
    a = _row(valid_log, log_id="aaaaaaaa-0000-4000-8000-000000000001")
    b = _row(valid_log, log_id="aaaaaaaa-0000-4000-8000-000000000002", reason="mein Freund Leon hat gesagt das stimmt nicht")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(a))
    w.writeheader()
    for r in (a, b):
        w.writerow({**r, "verification_actions": ";".join(r["verification_actions"]), "edit_ratio": ""})
    res = client.post("/api/classify", params={"store": "false"},
                      files={"file": ("batch.csv", buf.getvalue().encode(), "text/csv")})
    assert res.status_code == 200, res.text
    s = res.json()["summary"]
    assert s["n_total"] == 2 and s["n_rejected_pii"] == 1
    assert "Leon" not in res.text

    jsonl = "\n".join(json.dumps(_row(valid_log, log_id=f"bbbbbbbb-0000-4000-8000-00000000000{i}")) for i in range(3))
    res = client.post("/api/classify", params={"store": "false"},
                      files={"file": ("batch.jsonl", jsonl.encode(), "application/x-ndjson")})
    assert res.status_code == 200 and res.json()["summary"]["n_total"] == 3

    res = client.post("/api/classify", params={"store": "false"}, json=[a])
    assert res.status_code == 200 and res.json()["results"][0]["status"] in ("classified", "abstained")


def test_invalid_rows_reported_without_content(client, valid_log):
    bad = _row(valid_log, pupil_name="Lena Müller")
    res = client.post("/api/classify", params={"store": "false"}, json=[bad])
    body = res.json()
    assert body["summary"]["n_invalid"] == 1
    assert "Lena" not in res.text
    assert body["summary"]["invalid_rows"][0]["errors"][0]["type"] == "extra_forbidden"


def test_health_reports_offline_without_key(client, monkeypatch):
    for k in ("LLM_PROVIDER", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "none")
    h = client.get("/api/health").json()
    assert h["offline"] is True and h["llm_provider"] == "none" and h["logs_loaded"] >= 160
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")  # provider named but no key -> still offline
    assert client.get("/api/health").json()["offline"] is True


def test_every_endpoint_responds(client):
    assert client.get("/api/classes").status_code == 200
    assert client.get("/api/framework").json()["competences"].__len__() == 19
    assert client.get("/api/classes/7B-2027/summary").status_code == 200
    assert client.get("/api/classes/7B-2027/tips").status_code == 200
    assert client.get("/api/classes/NOPE-2027/summary").status_code == 404
    assert client.get("/api/transparency/system").json()["is_automated"] is True
    assert "Transparenz" in client.get("/api/transparency/system", params={"format": "md", "lang": "de"}).text
    assert client.get("/api/transparency/example").status_code == 200
    assert client.get("/api/metrics").json()["golden"]["n_logs"] >= 40
    tip = client.get("/api/classes/7B-2027/tips").json()["tips"][0]["id"]
    assert client.post(f"/api/classes/7B-2027/tips/{tip}/feedback", json={"useful": True}).json()["useful"] >= 1



def test_example_kinds_for_the_decision_switch(client):
    """The dashboard's "See one decision" switch shows every kind that has a real case.
    Sorted, left-to-teacher and blind acceptance must exist in the demo data; "ambiguous" is shown only
    when a log actually carries AMBIGUOUS_MULTI_DOMAIN (never substituted), otherwise the API says 404."""
    seen = {}
    for kind in ("classified", "abstained", "blind"):
        r = client.get(f"/api/transparency/example?kind={kind}")
        assert r.status_code == 200, kind
        seen[kind] = r.json()["result"]
    assert seen["classified"]["status"] == "classified" and seen["classified"]["confidence"] >= 0.8
    assert seen["abstained"]["status"] == "abstained" and seen["abstained"]["abstain_reasons"]
    assert "BLIND_ACCEPTANCE" in seen["blind"]["flags"]
    amb = client.get("/api/transparency/example?kind=ambiguous")
    assert amb.status_code in (200, 404)
    if amb.status_code == 200:
        assert "AMBIGUOUS_MULTI_DOMAIN" in amb.json()["result"]["flags"]
    # optional=true: "no case" is 204 with an empty body (the dashboard asks for every kind), never a substitute
    opt = client.get("/api/transparency/example?kind=ambiguous&optional=true")
    assert opt.status_code == (200 if amb.status_code == 200 else 204)
    if opt.status_code == 204:
        assert opt.content == b""
    assert client.get("/api/transparency/example?kind=classified&optional=true").status_code == 200
