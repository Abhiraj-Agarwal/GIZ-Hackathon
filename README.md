# KI-Kompetenz-Navigator · AI Competence Navigator

A **zero-PII classifier** that sorts anonymised pupil AI decision logs (accept / change / reject + reason + self-confidence)
into the four domains of the **OECD/EC AI Literacy Framework (AILit, 2026)** — Engage with AI, Create with AI, Manage AI,
Shape AI — with grounded rationales, abstention, transparency labels and a bilingual (DE/EN), **class-only** teacher
dashboard with next-lesson tips. No pupil is ever identified, graded or ranked.

GIZ AI Innovation Challenge 2027 · Challenge I · Abhiraj Agarwal

## Quickstart (3 commands, fully offline, no API key)

```bash
make setup        # venv + Python deps (+ npm ci if the frontend needs building)
make test         # 128 automated tests
make demo         # → http://localhost:8000 (product site) · http://localhost:8000/app/ (dashboard)
```

No GNU make (e.g. Windows)? Every target is also `python tasks.py <target>`: `python tasks.py setup test demo`.
The repo ships the trained model, the metrics and the built frontend, so `make demo` works straight after `setup`.
To rebuild everything from scratch: `make data train eval build docs`.

| Target | What it does |
|---|---|
| `data` | deterministic synthetic logs (`--seed 2027`, 480 logs, same seed ⇒ same bytes) |
| `train` | trains the calibrated model, tunes α/τ/δ on a synthetic **dev** split, writes `config/thresholds.yaml` + model card |
| `eval` | evaluates on the held-out golden set → `reports/metrics/{metrics.json,summary.md}` + figures |
| `test` | pytest (schema, PII, grounding, abstention, flags, golden regression, k-anonymity, κ, API) |
| `build` | `npm ci && npm run build` → `frontend/dist` (site at `/`, dashboard at `/app/`), served by FastAPI |
| `smoke` | hits every endpoint of a running server (`scripts/smoke_api.py`) |
| `docs` | report PDF, slide deck, demo script, README metrics block, then `check_numbers.py` |
| `classify` | `python tasks.py classify <file.csv or .jsonl> [out_dir]` (or `make classify FILE=…`): the same pipeline without the UI; writes `results.jsonl`, `class_summary.json` (k-anonymised) and the transparency label (JSON, DE/EN Markdown) to `reports/classify/<file>/` |
| `package` | builds `GIZ2027_Abhiraj_Agarwal_ChI.zip` |

## Results (held-out golden set — headline)

The model is trained on synthetic, template-generated logs, so in-sample numbers are inflated and are **not** the headline.
The golden set is hand-written in a different style (slang, typos, mixed DE/EN) and never used for training or tuning.
This block is generated from `reports/metrics/metrics.json` by `scripts/build_report.py`.

<!-- METRICS:START -->
| Golden set (held out, n = 50) | Value | Target | |
|---|---|---|---|
| Selective accuracy (configured τ/δ) | 90.3 % | ≥ 85 % | met |
| Coverage | 77.5 % | ≥ 65 % | met |
| ECE (final ensemble) | 0.105 | ≤ 0.1 | missed |
| Accuracy without abstention | 87.5 % | — |  |
| Rules-only accuracy (lexicon alone) | 70.0 % | — |  |
| Grounding pass rate | 100 % | 100% | met |
| Blind-acceptance precision / recall | 100 % / 100 % | — |  |
| PII recall / false-positive rate | 100 % / 0 % | 100% / 0% | met |
| Synthetic in-sample selective accuracy (inflated) | 100.0 % | — | not a headline |

95% bootstrap CI — selective accuracy 79.3–100.0 %, coverage 65.0–90.0 %, ECE 0.089–0.241. Model `ailit-lrcal-2026-12-19-29ef0f78`, τ = 0.55, δ = 0.15, α = 0.8.
<!-- METRICS:END -->

Full table: [`reports/metrics/summary.md`](reports/metrics/summary.md) · figures: [`docs/figures/`](docs/figures).

## Architecture

```mermaid
flowchart LR
  A[CSV / JSONL upload<br/>or startup data] --> B[PII guard<br/>reject + redact]
  B -->|clean| C[Schema<br/>extra=forbid]
  C --> D[Cue lexicon<br/>135 DE/EN cues → evidence spans]
  C --> E[TF-IDF + structured features<br/>calibrated logistic regression]
  D --> F[Ensemble α·LR + (1−α)·rules]
  E --> F
  F --> G[Abstention τ, δ · flags]
  G --> H[Grounding validator]
  H --> I[Template rationale DE/EN<br/>optional LLM rephrase, validated]
  I --> J[Transparency label]
  G --> K[In-memory store]
  K --> L[k-anonymous class aggregates]
  L --> M[Next-lesson tips]
  L --> N[React dashboard · 4 tabs]
  K --> O[Teacher validation queue<br/>ephemeral ids → κ]
```

- `backend/app/core/` — all logic, **framework-free** (no FastAPI imports; asserted by a test).
- `backend/app/api/` — thin FastAPI routes; `backend/app/main.py` also serves `frontend/dist`: the product site at `/` and the dashboard at `/app/` (one process, one URL; old `/tips`-style links redirect).
- `frontend/` — Vite + React 18 + TypeScript + Tailwind + Recharts; all strings in `src/i18n/{de,en}.json`; English by default, *Deutsch* button top right (site and dashboard share the choice). Urbanist + DM Mono are self-hosted (no font CDN).
- `frontend/site/` — the static product site (English), built with the taste-skill kit and copied into `frontend/dist` by the Vite build; it shares the dashboard's palette, type and motion. Its metrics are checked by `check_numbers.py`.
- `config/thresholds.yaml` — τ, δ, α, k, blind-acceptance rules; changing a value changes behaviour (tested).

**The model decides, the LLM only phrases.** The domain comes from rules + a calibrated statistical model. If
`LLM_PROVIDER` is set, an LLM may rephrase the template rationale; the paraphrase is rejected (template kept, fallback
counted) if it adds a quote, number or competence id that is not in the evidence, or drops the competence id.

## What is real vs. simulated

| Real (implemented, tested) | Simulated / not yet done |
|---|---|
| PII guard, schema, classifier, abstention, flags, grounding, rationale, transparency label | All training data is **synthetic** (`backend/data/synthetic/DATA_CARD.md`) |
| k-anonymous aggregation with complementary suppression | Golden set is hand-written by the same author (different style, held out) |
| Next-lesson tips rule engine (10 rules, DE + EN) | German text **not reviewed by a native-speaker teacher** |
| Teacher validation queue + own Cohen's κ (tested against scikit-learn) | **No real teachers or classes** have used it yet |
| FastAPI + 6-page bilingual UI, Playwright smoke test | Optional LLM paraphrase is implemented but untested against live providers (offline by default) |
| Offline operation, deterministic data, CI workflow | `USE_EMBEDDINGS` is reserved; a sentence-embedding backend is **not implemented** |

## Privacy by design

- `DecisionLog` uses `extra="forbid"` → a `name`, `pupil_id` or any other unknown column makes the row invalid; the error
  report lists field names only, never values.
- The PII guard runs **first** on `reason` and `ai_output_excerpt` (e-mails, phone numbers incl. +49/0-prefixed, social
  handles, @mentions, street addresses, pupil-age birth dates, self-stated ages, self-introductions, student ids,
  honorific + surname, ~400 first names in a name context). A hit rejects the whole log; the text becomes `[ENTFERNT]`;
  only a per-class counter is kept. Look-alikes such as Goethe, Python, Paris, Marie Curie are not flagged.
- Every dashboard cell with 1–4 logs is hidden (`k_min_group = 5`), **and** so is every cell in a group whose total is
  1–4 (otherwise visible zeros would reveal the hidden ones), and nested cells inherit their parent's suppression.
- There is no endpoint that returns anything per pupil; a test walks the OpenAPI schema. The validation queue uses
  ephemeral item ids, never log ids. Timestamps are ISO weeks only. Raw logs live in process memory; SQLite holds only
  class-level counters and validation labels.
- Regulatory notes (verified 2026-12-19 via consolidated mirrors of the official texts, see `DECISIONS.md` D0.7): EU AI Act
  Art. 50 transparency, Art. 4 AI literacy, Annex III 3(b) (evaluating learning outcomes is high-risk — the product is
  deliberately class-level only; a legal assessment is still required before a pilot); GDPR Art. 5(1)(c), 25, 35.

## How teacher validation works

1. **Teacher validation** page → *Start a queue of 10 items*: 50 % abstained/low-confidence + 50 % random, shown only as
   reason, decision, tool and task, under ephemeral ids.
2. The teacher picks a domain or *Unclear* (keyboard 1–5). Model abstentions count as *Unclear*.
3. Raw agreement, Cohen's κ and override counts update live; κ < 0.6 ⇒ recommendation to raise τ by 0.05, review the
   lexicon and retrain. Teacher judgement always overrides. The pre-deployment protocol (2 teachers × 60 logs, go-live at
   κ ≥ 0.6) is in the report.

## Deliverables

- `backend/data/synthetic/decision_logs.jsonl` (480 logs) + `DATA_CARD.md`; `backend/data/golden/` (50 golden logs, 32 PII fixtures)
- `docs/report/report.pdf` (4 pages) · `docs/slides/deck.pptx` (6 slides) + `slides_outline.md` · `docs/demo/DEMO_SCRIPT.md`
- `docs/figures/` (reliability, risk–coverage, confusion, pipeline, UI screenshots)
- `EVIDENCE.md` (gate evidence), `DECISIONS.md` (every non-obvious choice), `MASTER_CHECKLIST.md`, `CLAUDE.md`

## Limitations

Synthetic training data; golden set small (n = 50) so intervals are wide; one primary (+ one alternative) domain per
reason; the calibration target is narrowly missed on golden (see table) and calibration fitted on synthetic data does not
transfer well; three golden errors are lexical cue collisions ("automatisch", "reflection", "feed"); light theme only;
not yet tested with real teachers.
