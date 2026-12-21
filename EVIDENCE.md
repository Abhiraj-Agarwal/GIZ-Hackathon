# EVIDENCE.md

Gate evidence: command + key output lines. Newest gate at the bottom.

## Gate 0 — scaffold (2026-12-19)
```
$ python tasks.py setup   (venv + requirements-dev.txt installed)
$ cd backend && python -c "import app.core.framework as f; assert len(f.load())==19"
framework OK: 19 competences
```

## Gate 1 — data & schema (2026-12-19)
```
$ python tasks.py data   (run twice)
wrote 240 logs -> backend/data/synthetic/decision_logs.jsonl  sha256=d08b92e741ab6632dacc3af7a5b428ab21cc02b440a16fb7fcf1749ecaff205d
wrote 240 logs -> backend/data/synthetic/decision_logs.jsonl  sha256=d08b92e741ab6632dacc3af7a5b428ab21cc02b440a16fb7fcf1749ecaff205d
$ python scripts/build_fixtures.py
golden: 50 logs; pii fixtures: 32 (22 PII, 10 look-alikes)
$ pytest tests/test_schema.py tests/test_pii.py tests/test_synthetic.py -q  (pipeline-dependent PII tests deferred to Phase 2)
60 passed, 2 deselected
PII recall on attack fixtures: 22/22 = 100 %, false positives on look-alikes: 0/10 = 0 %
Composition: 190 clear (>=28/domain, every competence >=3), 20 ambiguous, 15 blind acceptance,
5 overconfident reject, 5 empty reason, 5 off-topic; DE 51 % / EN 49 %; accept 47 % / change 25 % / reject 28 %.
```

## Gate 2 — classifier (2026-12-19)
```
$ time (python tasks.py train && python tasks.py eval)        -> real 0m23.8s (offline, CPU)
model ailit-lrcal-2026-12-19-e51d9a1f · calibration sigmoid, StratifiedKFold(5) · alpha 0.8 · tau 0.6 · delta 0.25
$ cat reports/metrics/summary.md   (golden = headline, held out)
selective accuracy @ configured thresholds | 90.0% | target >= 85% met
coverage @ configured thresholds            | 75.0% | target >= 65% met
ECE final ensemble                          | 0.1251 | target <= 0.10 MISSED (95% CI 0.097-0.260, n=40, underconfident at low confidence)
grounding pass rate                         | 100.0% (golden and synthetic)
should-abstain abstained or flagged         | 100.0%
blind-acceptance precision / recall         | 100% / 100%
PII recall / FP                             | 100% / 0%
classification time 240 logs                | 1.09 s
$ pytest -q  -> 94 passed
every abstained result has >=1 reason; every classified result has >=1 evidence entry (asserted in tests/test_grounding.py)
```

## Gate 3 — API & aggregation (2026-12-19)
```
$ uvicorn app.main:app --port 8765   (cwd backend)
$ python scripts/smoke_api.py http://127.0.0.1:8765
PASS  GET /api/health  model=ailit-lrcal-2026-12-19-29ef0f78 offline=True logs=480
PASS  GET /api/classes  classes=['5A-2027', '7B-2027', '8A-2027', '9C-2027', 'Q1-2027']
PASS  GET /api/framework  19 competences
PASS  GET /api/classes/7B-2027/summary  n_logs={'n': 144} blind={'value': 0.0972, 'n': 144}
PASS  GET summary sparse week (k-anonymity)  n_logs={'suppressed': True}
PASS  GET /api/classes/8A-2027/tips  Fast acceptances without reason or check: 18% of logs (n=120).; No verification action in 74% of logs (n=120).; On essays the “AI or not?” question is rare: 11% (n=19).
PASS  POST tip feedback  {"tip_id": "blind_acceptance_three_sources", "useful": 1, "not_useful": 0}
PASS  GET /api/transparency/system  tl-1.0
PASS  GET /api/transparency/system?format=md  2530 chars
PASS  GET /api/transparency/example  Assigned to Engage with AI (ENG-3: Accept, revise or reject), confidence 94%. Decision: ac
PASS  GET /api/metrics  golden sel.acc=0.9032 cov=0.775
PASS  POST /api/validation/7B-2027/sample  first item id=57bed68e-6c3a-4307-a6e1-f6f9bd0f755b
PASS  POST /api/validation/items/{item_id} x5  
PASS  GET /api/validation/7B-2027/agreement  kappa=1.0 status=ok
PASS  POST /api/classify (CSV upload)  {"n_total": 18, "n_classified": 11, "n_abstained": 5, "n_rejected_pii": 2, "n_invalid": 0}
PASS  GET / (frontend or hint)  

ALL PASS
$ pytest -q  -> 115 passed
```

## Gate 4 — frontend (2026-12-19)
```
$ cd frontend && npm run build        -> tsc -b && vite build: ✓ built, 0 errors (strict TS, noUnusedLocals)
$ npx playwright test e2e/smoke.spec.ts (Chrome channel, FastAPI serving frontend/dist on :8010)
  ok overview loads, domain card opens drawer, suppression is visible
  ok language toggle and every page renders  (all 6 pages, EN)
  ok teacher validation updates kappa
  ok upload rejects the two PII rows
  4 passed
$ SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts -> docs/figures/ui_*.png (10 screenshots, DE + EN + mobile 390px)
Contrast (WCAG AA): ink-500 5.81:1, ink-400 4.86:1 on white, banner 7.48:1; domain hues = validated categorical slots 1-4,
always paired with a text label; keyboard: skip link, visible focus ring, drawer focus + Esc, validation keys 1-5.
```

## Gate 5 — tests & CI (2026-12-19)
```
$ mingw32-make test        (Makefile -> python tasks.py test -> pytest -q)
121 passed
$ pytest --cov=app  (full report: reports/coverage.txt)
TOTAL 93 %; every app/core module >= 85 % (abstention 100, aggregate 99, classifier 99, features 100,
pipeline 96, pii_guard 95, grounding 92, validation 89, tips 89, io 85)
Test cases: 121 (58 test functions + parametrised cases) covering schema, PII, synthetic data, grounding,
abstention, flags, golden regression, transparency, aggregation/privacy, validation/kappa, API, model.
CI: .github/workflows/ci.yml — Python 3.11: make data train test + data reproducibility diff; Node 20: npm ci && npm run build.
```

## Gate 6 — report, slides, demo (2026-12-19)
```
$ python tasks.py docs
report.pdf: 4 pages (A4, 11 pt)          (checked programmatically with pypdf; build fails outside 3-4)
deck.pptx: 6 slides                      (python-pptx; rendered via PowerPoint export and reviewed)
checked 144 numbers
all numbers trace to reports/metrics/metrics.json or documented protocol constants
Self-test: appending "accuracy 93.7% and ECE 0.042" to slides_outline.md -> both flagged UNTRACEABLE, exit 1.
docs/demo/DEMO_SCRIPT.md rendered from DEMO_SCRIPT.template.md with metrics + collected test count.
```

## Gate 7 — package & clean room (2026-12-19)
```
$ python tasks.py package
GIZ2027_Abhiraj_Agarwal_ChI.zip: 157 files, 5.25 MB; secret scan clean; listing -> reports/zip_listing.txt
$ python scripts/cleanroom.py      (full log: reports/cleanroom_log.txt)
unzipped GIZ2027_Abhiraj_Agarwal_ChI.zip (5.25 MB) -> %TEMP%\giz_cleanroom\GIZ2027_Abhiraj_Agarwal_ChI
contains .env: False · _reference: False · node_modules: False
tasks.py setup  -> fresh venv + pip install, framework OK: 19 competences   (191 s, network for PyPI only)
tasks.py data   -> 480 logs sha256=29ef0f78d8f533d81bd77cb7338d2c990ff64592a10076c28f030e2179566ecd (identical to repo)
tasks.py train  -> trained in 10.1 s
tasks.py test   -> 121 passed
demo            -> cold start to healthy 4.2 s; /api/health offline=true, logs_loaded=480; / -> 200, frontend served
CLEAN-ROOM: ALL STEPS PASSED
```
Note: Gate 1 above records the earlier 240-log hash; the final dataset is 480 logs (DECISIONS D3.1) with the hash shown here.

## Gate 8 — UI refactor (2026-12-19)
```
# product site (frontend/site), taste-skill 2.5.1
$ node <skill>/scripts/gate.mjs index.html
GATE: OPEN 2 (rounds used up)     # edge-right on nav actions at 390; #privacy sparse at 390 -> both fixed after
$ node <skill>/scripts/consistency.mjs index.html --quick --widths 1440,390 ...
1440x900  10 screens  0 FAIL  16 WARN
390x844   10 screens  0 FAIL  9 WARN
first screen at 1280, 1152, 1024, 896, 768  0 FAIL  0 WARN
$ node <skill>/assets/layout/check.mjs --sizes 1440x900,1024x768,820x1180,768x1024,390x844
no findings
waivers.json: []

# dashboard palette on the new panel surface
$ node dataviz/scripts/validate_palette.js "#257de0,#f47230,#00b894,#f2a600" --mode light --surface "#f7fbfd"
[PASS] Lightness band · [PASS] Chroma floor · [PASS] CVD separation (worst ΔE 11.8) · [PASS] Normal-vision floor (23.8)
[WARN] Contrast vs surface -> relieved: every mark has its count printed next to it

$ cd frontend && npm run build
dist/app/index.html … ✓ built   (site copied to dist/: index.html, privacy.html, assets/, favicon.svg, share.jpg)
$ npx playwright test e2e/smoke.spec.ts
5 passed (17.3s)                 # 4 existing tests on /app/*, 1 new: site hero -> /app/, /tips -> /app/tips
$ SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts
1 passed                          # docs/figures/ui_*.png re-captured
$ cd backend && ../.venv/Scripts/python -m pytest -q
121 passed, 1 warning
$ python scripts/smoke_api.py http://127.0.0.1:8011
... PASS  GET / (product site or hint) · PASS  GET /app/ (dashboard) · ALL PASS
route probe: / 200 · /app/ 200 · /app/tips 200 · /tips 308 -> /app/tips · /privacy.html 200 · /nope 404 · /api/nope 404 · /../.env 404
$ python tasks.py docs
report.pdf: 4 pages · deck.pptx: 6 slides · checked 150 numbers · all numbers trace to metrics.json
Self-test: injecting "accuracy 93.7% and ECE 0.042" into the site -> both UNTRACEABLE, exit 1;
           the same text inside a data-example element -> skipped, exit 0; page restored byte for byte.
$ python tasks.py package
GIZ2027_Abhiraj_Agarwal_ChI.zip: 561 files, 6.85 MB; secret scan clean
$ python scripts/cleanroom.py
tasks.py test -> 121 passed · cold start to healthy 6.2s
/ -> 200, product site served: True · /app/ -> 200, dashboard served: True
CLEAN-ROOM: ALL STEPS PASSED
```
Encoding fix: two cp1252 quote bytes in the Gate 4 tips line were re-encoded as UTF-8 quotes.

## Phase 10 — Production pass on the dashboard (2026-12-20)

```text
$ git pull --ff-only            # 8d8e12f -> 8123ec4 (PR #1 "Simplify the UI" merged)
$ cd backend && ../.venv/Scripts/python -m pytest -q
122 passed, 1 warning           # 121 + test_example_kinds_for_the_decision_switch
$ cd frontend && npm run build
Decides-*.js 15.32 kB (gzip 5.30) · CalibrationCharts-*.js 401.68 kB (gzip 109.85, lazy) · index-*.js 226.29 kB (gzip 73.67)
  before: Decides-*.js 412.24 kB (gzip 113.35)
$ npx playwright test e2e/smoke.spec.ts e2e/a11y.spec.ts
18 passed                       # 6 smoke (unchanged) + 10 axe WCAG 2.2 AA scans (1440 + 390 px) + 2 keyboard
  before the fixes: 8 of 10 axe scans failed (label-content-name-mismatch, aria-prohibited-attr; svg-img-alt once
  the "More" sections were scanned too)
$ SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts
1 passed                        # 15 docs/figures/ui_*.png for the three-page UI
$ python tasks.py docs
report.pdf: 4 pages (A4, 11 pt) · deck.pptx: 6 slides · checked 152 numbers
all numbers trace to reports/metrics/metrics.json or documented protocol constants   # docs/UI_GUIDE.md now included
$ python scripts/smoke_api.py http://127.0.0.1:8011
ALL PASS
$ curl /api/transparency/example?kind=ambiguous&optional=true   -> 204
$ npx lighthouse@12 --preset=desktop (performance / accessibility / best-practices)
/            100 / 100 / 100   LCP 409 ms  CLS 0.000
/app/        100 / 100 / 100   LCP 0.6 s   CLS 0.001
/app/decides  99 / 100 / 100   LCP 875 ms  CLS 0.001   (best-practices was 96 before optional=true: console 404)
/app/upload  100 / 100 / 100   LCP 600 ms  CLS 0.000
```


## Phase 11 — Final pass (2026-12-20)

```text
$ python tasks.py eval          # new keys only; every existing metric unchanged
golden: n_ambiguous 8 · sorted acceptably 7 · left to teacher 1 · flag precision 0.0 · recall 0.0
synthetic_in_sample: n_ambiguous 38 · sorted 22 · left 16 · flag precision 0.7273 · recall 0.4211
$ cd backend && ../.venv/Scripts/python -m pytest -q
128 passed, 1 warning           # 122 + 3 abstention + 3 classify CLI
$ python tasks.py classify docs/demo/demo_upload.csv
18 rows read · 2 dropped for personal data · 0 invalid / 11 sorted · 5 left to the teacher / classes: 7B-2027
  (the dropped name and e-mail appear in no output file)
$ cd frontend && npx tsc -b && npm run build
Decides-*.js 7.39 kB · Check-*.js 8.30 kB · CalibrationCharts-*.js 401.68 kB (lazy) · index-*.js 226.21 kB
$ npx playwright test e2e/smoke.spec.ts e2e/a11y.spec.ts
20 passed                       # 6 smoke + 12 axe WCAG 2.2 AA scans (1440 + 390 px) + 2 keyboard
$ SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts
1 passed                        # docs/figures/ui_*.png for four tabs + frontend/site/dashboard.png
$ python tasks.py docs
report.pdf: 4 pages (A4, 11 pt) · deck.pptx: 6 slides · checked 158 numbers
all numbers trace to reports/metrics/metrics.json or documented protocol constants
$ npx lighthouse@12 (default mobile emulation; performance / accessibility / best-practices / seo)
/app/          92 / 100 / 100 / 100
/app/decides   83 / 100 / 100 / 100
/app/check     87 / 100 / 100 / 100
/app/upload    93 / 100 / 100 / 100
$ python tasks.py package       # after commit, so the zip has the new files (it is built from git ls-files)
GIZ2027_Abhiraj_Agarwal_ChI.zip: 577 files, 6.42 MB; secret scan clean
$ python scripts/cleanroom.py
tasks.py test -> 128 passed · cold start to healthy 5.2s
/ -> 200, product site served: True · /app/ -> 200, dashboard served: True
CLEAN-ROOM: ALL STEPS PASSED
```


## Phase 12 — English default, language button (2026-12-20)

```text
$ cd frontend && npx tsc -b && npm run build
$ npx playwright test e2e/smoke.spec.ts e2e/a11y.spec.ts
22 passed                       # 8 smoke (2 new: English default + site switch carries over) + 12 axe scans + 2 keyboard
$ SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts
1 passed                        # docs/figures/ui_*_de.png, site/dashboard.png (EN), site/dashboard_de.png (DE)
$ python scripts/check_numbers.py
checked 164 numbers             # +6: the German site copy (0,55 · 0,15 · 77,5 % · 90,3 % · 0,105 · 0,10)
all numbers trace to reports/metrics/metrics.json or documented protocol constants
  self-test: German "0,042" injected -> UNTRACEABLE NUMBERS, exit 1; file restored
$ npx lighthouse@12 (default mobile emulation; performance / accessibility / best-practices / seo)
/       100 / 100 / 100 / 100
/app/    93 / 100 / 100 / 100
$ python tasks.py package && python scripts/cleanroom.py      # from the committed tree
GIZ2027_Abhiraj_Agarwal_ChI.zip: 580 files, 6.58 MB; secret scan clean
tasks.py test -> 128 passed · CLEAN-ROOM: ALL STEPS PASSED
```

## Phase 13 — Docs, demo video script, readability pass (2026-12-20)
```
$ cd backend && ../.venv/Scripts/python -m pytest -q
128 passed, 1 warning
$ cd frontend && npm run e2e
22 passed (52.0s)
$ SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts
1 passed (27.0s)
$ python tasks.py docs
report.pdf: 4 pages (A4, 11 pt)
deck.pptx: 7 slides
checked 191 numbers
all numbers trace to reports/metrics/metrics.json or documented protocol constants
```

## Phase 14 — Repo cleanup and setup guide (2026-12-21)
```
$ cd backend && ../.venv/Scripts/python -m pytest -q
129 passed, 1 warning
$ uvicorn app.main:app   (LLM_PROVIDER=gemini with a key, on-disk DB)
loaded 480 synthetic logs (392 classified, 88 abstained) in 2.58s · startup complete after ~6 s
$ cd frontend && npm run e2e
22 passed (1.0m)
$ python tasks.py docs
report.pdf: 4 pages (A4, 11 pt) · deck.pptx: 7 slides · checked 189 numbers, all trace
```
```
$ python tasks.py package && python scripts/cleanroom.py      # from the committed tree
GIZ2027_Abhiraj_Agarwal_ChI.zip: 212 files, 6.91 MB; secret scan clean
cold start to healthy: 5.1s · / -> 200 · /app/ -> 200 · CLEAN-ROOM: ALL STEPS PASSED
```
