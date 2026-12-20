# CLAUDE.md — KI-Kompetenz-Navigator / AI Competence Navigator

Read order for any agent session: **CLAUDE.md → MASTER_CHECKLIST.md → README.md → code**.

## Product
A zero-PII classifier that sorts anonymised pupil AI decision logs (accept / change / reject + reason +
self-confidence) into the four OECD/EC **AILit 2026** domains (Engage, Create, Manage, Shape AI; 19
competences). It produces grounded rationales, abstention flags, transparency labels, and a bilingual
(EN default / DE, switch top right) **class-only** teacher dashboard with next-lesson tips. Client: German EdTech SME.
Built for GIZ AI Innovation Challenge 2027, Challenge I.

## Non-negotiable rules
1. **Checked means evidenced.** `[x]` in MASTER_CHECKLIST.md only with command output in EVIDENCE.md.
2. **Never invent numbers.** Every metric in README/report/slides comes from `reports/metrics/metrics.json`
   (written by `backend/scripts/evaluate.py`). `scripts/check_numbers.py` enforces this.
3. **Zero PII by construction.** No pupil identifier, name, email, birth date or free-text identity anywhere.
   `DecisionLog` uses `extra="forbid"`. The PII guard runs first; raw PII is never stored or logged.
   Class-level aggregates only, k-anonymity (`k_min_group=5`) on every cell. No per-pupil endpoint.
4. **The model decides, the LLM only phrases.** Domain decision = lexicon rules + calibrated logistic
   regression. An optional LLM may only paraphrase a template rationale and must pass `grounding.validate_paraphrase`.
5. **Runs fully offline.** `LLM_PROVIDER=none` is the default; nothing requires network or keys.
6. **Debug loop.** Change → run tests → fix → rerun. Never weaken a test; log test fixes in DECISIONS.md.
7. **Secrets** only in `.env` (git-ignored). Never commit or package `.env`.
8. **Golden set is held out.** `backend/data/golden/*` is never used for training or threshold tuning.

## Layout
- `backend/app/core/` — pure Python, **no FastAPI imports** (tested). All logic lives here.
- `backend/app/api/` — thin FastAPI routes. `backend/app/main.py` mounts `/api` + serves `frontend/dist`.
- `backend/scripts/` — generate_synthetic, train, evaluate, make_figures.
- `config/thresholds.yaml` — tau, delta, alpha, k, blind-acceptance rules (runtime-wired).
- `frontend/` — Vite + React 18 + TS + Tailwind + Recharts; strings only in `src/i18n/{de,en}.json`.
- `scripts/` — smoke_api, build_report, build_slides, check_numbers, package_zip, cleanroom.

## Commands (`make X` or `python tasks.py X`)
`setup data train eval test build demo smoke docs check package cleanroom`

Python runs from `backend/` (package `app`). Tests: `cd backend && ../.venv/Scripts/python -m pytest -q`.
