# MASTER CHECKLIST — GIZ 2027 Ch I · AI Competence Navigator

`[x]` only with evidence in EVIDENCE.md.

### Phase 0 — Scaffold
- [x] Repo structure, `git init`, `.gitignore`
- [x] `CLAUDE.md`
- [x] `Makefile` targets (setup data train eval test build demo package) → `tasks.py`
- [x] Reference repos in `_reference/`; 10 pattern notes in DECISIONS.md
- [x] 19 competences verified; `ailit_competences.json` (paraphrased, source_url + accessed)
- [x] `.env.example`
- [x] **Gate 0:** `make setup`; framework loads 19

### Phase 1 — Data & schema
- [x] `schema.py` (extra="forbid", validators)
- [x] `pii_guard.py` + tests
- [x] `generate_synthetic.py` (seeded) ≥160 logs, distribution table
- [x] Every generated log passes schema + PII guard
- [x] `golden_fixtures.jsonl` (40), `pii_attack_fixtures.jsonl` (20 + 10 look-alikes)
- [x] `DATA_CARD.md`
- [x] **Gate 1:** identical SHA-256 twice; schema/pii/synthetic tests green; PII recall 100 %, FP 0 %

### Phase 2 — Classifier
- [x] `lexicon.py` (~150 cues DE+EN, offsets)
- [x] `features.py`, `classifier.py`, `train.py` (+ model_card.json)
- [x] `abstention.py`, `flags.py`, `grounding.py`, `rationale.py`, `transparency.py`
- [x] `evaluate.py` → `reports/metrics/{metrics.json, summary.md}`
- [x] `make_figures.py` → reliability, risk-coverage, confusion PNGs
- [x] tau/delta/alpha tuned on dev only, logged
- [x] **Gate 2:** train+eval < 2 min offline; grounding 100 %; abstained ⇒ ≥1 reason; classified ⇒ ≥1 evidence

### Phase 3 — API & aggregation
- [x] All §2.4 endpoints with Pydantic response models
- [x] `aggregate.py` k-anonymity on every cell
- [x] `tips.py` + `tips.yaml` (≥8 rules, DE+EN)
- [x] `validation.py` + own Cohen's κ (tested vs sklearn)
- [x] Startup loads + classifies synthetic logs
- [x] **Gate 3:** smoke script hits every endpoint (200 + key fields)

### Phase 4 — Frontend
- [x] Vite React TS + Tailwind + Recharts; typed client; DE/EN dictionaries
- [x] 6 pages, drawer, suppression hatching, empty/loading/error states
- [x] `npm run build` served by FastAPI (dashboard at `/app/` since Phase 8; product site at `/`)
- [x] Accessibility pass
- [x] **Gate 4:** build clean; all pages load; screenshots

### Phase 5 — Tests & CI
- [x] ≥30 tests green
- [x] `.github/workflows/ci.yml`
- [x] coverage report; core ≥80 %
- [x] **Gate 5:** `make test` green, count in EVIDENCE.md

### Phase 6 — Report, slides, demo
- [x] report.pdf (3–4 pages, numbers from metrics.json)
- [x] deck.pptx (7 slides, speaker notes) + deck.pdf + slides_outline.md
- [x] DEMO_SCRIPT.md + fallback plan; DEMO_VIDEO_SCRIPT.md (10-minute video, page by page)
- [x] **Gate 6:** page count check; slide count; check_numbers.py passes

### Phase 7 — Package & clean-room
- [x] `package_zip` → `GIZ2027_Abhiraj_Agarwal_ChI.zip` (excludes .env, _reference, node_modules, venvs, .git)
- [x] Clean-room unzip + fresh venv + setup/data/train/test/demo
- [x] Listing saved; secret grep empty
- [x] Final README
- [x] **Gate 7:** clean-room log; ZIP size

### Phase 8 — UI refactor (product site + dashboard redesign)
- [x] Product site at `/` (`frontend/site`, taste-skill 2.5.1 kit, self-hosted Urbanist + DM Mono, no CDN)
- [x] taste-skill gate run; open FAILs fixed and re-checked (consistency 0 FAIL at 1440/390, layout check no findings)
- [x] Dashboard moved to `/app/` and restyled with the site's tokens, type and motion; DE/EN key parity kept
- [x] Domain palette re-validated on the new panel surface (dataviz validator)
- [x] FastAPI serves both; legacy dashboard paths redirect; traversal blocked
- [x] Playwright smoke on `/app/*` plus a site → dashboard test; screenshots re-captured
- [x] `check_numbers.py` covers the site (mocks marked `data-example` skipped; self-test)
- [x] **Gate 8:** pytest, e2e, smoke, docs, package and clean room green (EVIDENCE.md)
