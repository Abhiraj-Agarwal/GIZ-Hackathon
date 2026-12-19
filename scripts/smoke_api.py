"""Smoke-test every API endpoint of a RUNNING server (default http://127.0.0.1:8000).

    python scripts/smoke_api.py [base_url]
Exit code 0 only if every check passes. Uses only the standard library.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
ROOT = Path(__file__).resolve().parents[1]
ok_all = True


def call(method: str, path: str, body=None, raw: bytes | None = None, ctype: str = "application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"content-type": ctype} if data else {})
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read().decode("utf-8")
        return r.status, (json.loads(txt) if r.headers.get("content-type", "").startswith("application/json") else txt)


def check(name: str, cond: bool, detail: str = "") -> None:
    global ok_all
    ok_all &= bool(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}  {detail}")


st, h = call("GET", "/api/health")
check("GET /api/health", st == 200 and h["status"] == "ok", f"model={h['model_version']} offline={h['offline']} logs={h['logs_loaded']}")
st, c = call("GET", "/api/classes")
codes = [x["class_code"] for x in c["classes"]]
check("GET /api/classes", st == 200 and len(codes) >= 3, f"classes={codes}")
st, f = call("GET", "/api/framework")
check("GET /api/framework", st == 200 and len(f["competences"]) == 19, "19 competences")
st, s = call("GET", "/api/classes/7B-2027/summary")
check("GET /api/classes/7B-2027/summary", st == 200 and "competence_strip" in s and len(s["competence_strip"]) == 19,
      f"n_logs={s['n_logs']} blind={s['blind_acceptance_rate']}")
st, s = call("GET", "/api/classes/9C-2027/summary?week=2026-W47")
check("GET summary sparse week (k-anonymity)", st == 200 and s["n_logs"] == {"suppressed": True}, f"n_logs={s['n_logs']}")
st, t = call("GET", "/api/classes/8A-2027/tips")
check("GET /api/classes/8A-2027/tips", st == 200 and 1 <= len(t["tips"]) <= 3, "; ".join(x["why"]["en"] for x in t["tips"]))
st, fb = call("POST", f"/api/classes/8A-2027/tips/{t['tips'][0]['id']}/feedback", {"useful": True})
check("POST tip feedback", st == 200 and fb["useful"] >= 1, json.dumps(fb))
st, lab = call("GET", "/api/transparency/system")
check("GET /api/transparency/system", st == 200 and lab["is_automated"] is True, lab["label_version"])
st, md = call("GET", "/api/transparency/system?format=md&lang=de")
check("GET /api/transparency/system?format=md", st == 200 and "Transparenz" in md, f"{len(md)} chars")
st, ex = call("GET", "/api/transparency/example")
check("GET /api/transparency/example", st == 200 and ex["result"]["rationale"]["evidence"], ex["result"]["rationale"]["text_en"][:90])
st, m = call("GET", "/api/metrics")
check("GET /api/metrics", st == 200 and "risk_coverage" in m["golden"], f"golden sel.acc={m['golden']['selective_accuracy']} cov={m['golden']['coverage']}")
st, q = call("POST", "/api/validation/7B-2027/sample?n=10")
check("POST /api/validation/7B-2027/sample", st == 200 and len(q["items"]) == 10, f"first item id={q['items'][0]['item_id']}")
for it in q["items"][:5]:
    st, ack = call("POST", f"/api/validation/items/{it['item_id']}", {"agree": True})
check("POST /api/validation/items/{item_id} x5", st == 200 and ack["stored"], "")
st, ag = call("GET", "/api/validation/7B-2027/agreement")
check("GET /api/validation/7B-2027/agreement", st == 200 and ag["n_labelled"] >= 5, f"kappa={ag['kappa']} status={ag['status']}")
csv_bytes = (ROOT / "docs" / "demo" / "demo_upload.csv").read_bytes()
boundary = "----navigatorsmoke"
body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"demo_upload.csv\"\r\n"
        f"Content-Type: text/csv\r\n\r\n").encode() + csv_bytes + f"\r\n--{boundary}--\r\n".encode()
st, up = call("POST", "/api/classify?store=false", raw=body, ctype=f"multipart/form-data; boundary={boundary}")
check("POST /api/classify (CSV upload)", st == 200 and up["summary"]["n_rejected_pii"] == 2, json.dumps({k: up["summary"][k] for k in ("n_total", "n_classified", "n_abstained", "n_rejected_pii", "n_invalid")}))
st, root = call("GET", "/")
check("GET / (product site or hint)", st == 200, "")
if (ROOT / "frontend" / "dist" / "app" / "index.html").exists():
    st, _ = call("GET", "/app/")
    check("GET /app/ (dashboard)", st == 200, "")
print("\nALL PASS" if ok_all else "\nSOME CHECKS FAILED")
sys.exit(0 if ok_all else 1)
