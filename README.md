# KI-Kompetenz-Navigator · AI Competence Navigator

Pupils record whether they **accept, change or reject** an AI answer, with a short reason and how sure they were.
The Navigator sorts each reason into one of the four domains of the **OECD/EC AI Literacy Framework (AILit, 2026)**:
*Engage with AI*, *Create with AI*, *Manage AI* and *Shape AI*. It then shows the teacher **class totals only**, with a tip
for the next lesson. It never identifies, grades or ranks a pupil. It runs fully offline and needs no API key.

GIZ AI Innovation Challenge 2027 · Challenge I · Abhiraj Agarwal

![The class view of the dashboard](frontend/site/dashboard.png)

**Contents:**
[What it does](#what-it-does) ·
[Quickstart](#quickstart) ·
[Setup guide](#setup-guide) ·
[Using it](#using-it) ·
[Tests and checks](#tests-and-checks) ·
[Rebuilding from scratch](#rebuilding-from-scratch) ·
[Project structure](#project-structure) ·
[API](#api) ·
[Results](#results-held-out-golden-set) ·
[How it works](#how-it-works) ·
[Privacy by design](#privacy-by-design) ·
[Limitations](#limitations) ·
[Troubleshooting](#troubleshooting)

## What it does

| Brief deliverable | Where it is |
|---|---|
| 120+ synthetic anonymised logs, with ambiguous and blind-acceptance edge cases | `backend/data/synthetic/decision_logs.jsonl` (480 logs) and its [`DATA_CARD.md`](backend/data/synthetic/DATA_CARD.md) |
| A runnable four-domain classifier | `backend/app/core/`: the web app, `python tasks.py classify <file>`, or `POST /api/classify` |
| A transparency-label generator | `backend/app/core/transparency.py`: JSON plus German and English Markdown, attached to every result |
| A clickable class-level UI with next-lesson tips | `frontend/`: product site at `/`, dashboard at `/app/` |
| At least 15 automated tests | 129 pytest tests, plus Playwright smoke and accessibility tests |
| A 3–4-page technical report (AI uncertainty, teacher-validation protocol) | [`docs/report/report.pdf`](docs/report/report.pdf) |
| 5–7 slides | [`docs/slides/deck.pptx`](docs/slides/deck.pptx) (7 slides, speaker notes) and [`deck.pdf`](docs/slides/deck.pdf) |
| A 10-minute demo | [`docs/demo/DEMO_VIDEO_SCRIPT.md`](docs/demo/DEMO_VIDEO_SCRIPT.md) (video, English) and [`DEMO_SCRIPT.md`](docs/demo/DEMO_SCRIPT.md) (live, German) |

## Quickstart

You need **Python 3.11+** (Node is not needed: the built frontend ships in the repo).

```bash
git clone https://github.com/Abhiraj-Agarwal/GIZ-Hackathon.git
cd GIZ-Hackathon
python tasks.py setup     # creates .venv and installs the Python packages
python tasks.py test      # runs the 129 tests
python tasks.py demo      # starts the app
```

Then open **http://localhost:8000** for the product site, or **http://localhost:8000/app/** for the dashboard.
Stop the app with `Ctrl+C`.

Every `python tasks.py <target>` also works as `make <target>` if GNU make is installed.

## Setup guide

### 1. Prerequisites

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.11 or newer (CI uses 3.11, tested locally on 3.12) | everything |
| Git | any | cloning |
| Node.js + npm | 20 or newer | only to rebuild the frontend or run the browser tests |
| Microsoft PowerPoint | optional | only to export `deck.pdf` from the deck |

### 2. Install

**With the task runner (Windows, macOS, Linux):**

```bash
python tasks.py setup
```

This creates `.venv/`, installs `requirements-dev.txt` (which includes `requirements.txt`) and checks that the
framework file loads its 19 competences. If `frontend/dist` is missing, it also builds the frontend, which needs Node.

**By hand, if you prefer:**

```bash
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Windows (Git Bash):    source .venv/Scripts/activate
# macOS / Linux:         source .venv/bin/activate
pip install -r requirements-dev.txt
```

`requirements.txt` holds only what the app needs to run. `requirements-dev.txt` adds pytest, matplotlib and the
report/slide builders.

### 3. Configure (optional)

Nothing needs configuring: the defaults run offline. To change a setting, copy the template and edit it:

```bash
cp .env.example .env      # Windows PowerShell: Copy-Item .env.example .env
```

`.env` is git-ignored and is never packaged. Settings are read from the environment first, then from `.env`.

| Setting | Default | What it does |
|---|---|---|
| `LLM_PROVIDER` | `none` | `none`, `gemini`, `anthropic`, `groq` or `openai`. With a provider **and** its key, an LLM may rephrase the template rationale of a single classification or an upload. It never decides the domain, and a rephrasing that adds or drops evidence is rejected. The 480 demo logs loaded at startup always keep the template text. |
| `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY` | empty | Key for the chosen provider. Without a key the app stays offline. |
| `K_MIN_GROUP` | `5` (from `config/thresholds.yaml`) | Smallest group shown on the dashboard. Any cell with fewer logs is hidden. |
| `PORT` | `8000` | Port for `python tasks.py demo`. |
| `NAVIGATOR_DB` | `backend/var/navigator.sqlite3` | Where class-level counters, tip votes and teacher labels are kept. Use `:memory:` for a throw-away run. |
| `USE_EMBEDDINGS` | `false` | Reserved. A sentence-embedding backend is **not** implemented. |

Model thresholds (τ, δ, α, k and the blind-acceptance rules) live in [`config/thresholds.yaml`](config/thresholds.yaml).
Changing a value there changes behaviour, and a test checks that it does.

### 4. Run

```bash
python tasks.py demo
```

The server loads the 480 synthetic logs into memory in a few seconds and serves the product site, the dashboard and
the API from one process. For development, run the frontend dev server alongside it:

```bash
cd frontend
npm ci
npm run dev               # Vite on http://localhost:5173, API calls go to the running backend
```

## Using it

**The dashboard** (`/app/`) has four tabs. English is the default; the **Deutsch** button at the top right switches
the language, and the product site and the dashboard remember the same choice.

| Tab | What a teacher sees |
|---|---|
| **Class** | Totals for the chosen class and week, the four domains as bars, up to three next-lesson activities, and under *More detail* the 19 competences, how pupils checked AI output and their self-confidence. A domain row opens its detail. Any cell with fewer than five logs shows **< 5**. |
| **How it decides** | One anonymised log at a time: the evidence words highlighted, the domain probabilities, and the template rationale. Three examples: sorted, two domains, accepted without a check. |
| **Check** | Results on the held-out test set, why logs were left to the teacher in this class, a ten-log labelling queue (keys 1–5) with live Cohen's κ, the transparency label, and the calibration charts. |
| **Upload** | Drop a CSV or JSONL file of logs. Rows with personal data are rejected before anything is stored; the rest are classified and added to the class totals. Try `docs/demo/demo_upload.csv`, or download the empty template. |

**Without the UI**, classify a file from the command line:

```bash
python tasks.py classify docs/demo/demo_upload.csv
```

This writes `results.jsonl` (one result per log), `class_summary.json` (k-anonymised) and the transparency label
(JSON and DE/EN Markdown) to `reports/classify/demo_upload/`.

**Upload format:** one row per log with these columns: `log_id`, `class_code`, `grade_band`, `subject`, `task_type`,
`ai_tool_type`, `ai_output_excerpt`, `decision` (`accept` / `change` / `reject`), `reason`, `self_confidence` (1–5),
`decision_time_bucket`, `edit_ratio`, `verification_actions`, `iso_week` and `lang` (`de` or `en`). Any other column, such as a name, makes the
row invalid. See `frontend/public/template.csv` and `backend/app/core/schema.py`.

## Tests and checks

| Command | What it checks |
|---|---|
| `python tasks.py test` | 129 pytest tests: schema, PII guard, grounding, abstention, flags, golden-set regression, k-anonymity, Cohen's κ, the API, the CLI |
| `cd frontend && npx playwright install chromium` | one-time browser download for the tests below |
| `cd frontend && npm run e2e` | Playwright smoke tests (both languages, every tab, upload, labelling) and axe accessibility scans at 1440 px and 390 px |
| `python tasks.py smoke` | calls every endpoint of a server that is already running |
| `python tasks.py check` | every percentage and decimal in the README, report, slides, demo scripts and product site traces back to `reports/metrics/metrics.json` |
| `python tasks.py cleanroom` | unzips the submission into a fresh folder with a new venv, then runs setup, data, train and test, and starts the server once to check it answers |

The Playwright tests start their own server on port 8010, so nothing else has to be running.

## Rebuilding from scratch

The repo ships the synthetic data, the trained model, the metrics, the figures, the built frontend and the documents,
so none of these steps is needed to run the app. To regenerate everything:

| Command | Output |
|---|---|
| `python tasks.py data` | `backend/data/synthetic/decision_logs.jsonl`: 480 logs from seed 2027 (same seed, same bytes) |
| `python tasks.py train` | `backend/models/`: the calibrated model and its card; α, τ and δ tuned on a synthetic **dev** split, written to `config/thresholds.yaml` |
| `python tasks.py eval` | `reports/metrics/metrics.json` and `summary.md` on the held-out golden set, plus the figures in `docs/figures/` |
| `python tasks.py build` | `frontend/dist/` (needs Node 20+): the product site at `/` and the dashboard at `/app/` |
| `cd frontend && SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts` | the UI screenshots in `docs/figures/ui_*.png` and `frontend/site/dashboard*.png` |
| `python tasks.py docs` | `docs/report/report.pdf`, `docs/slides/deck.pptx`, both demo scripts and the metrics block below, then the number check |
| `python tasks.py package` | `GIZ2027_Abhiraj_Agarwal_ChI.zip`, built from the git-tracked files only (no `.env`, no `node_modules`, no venv) |

`python tasks.py all` runs data, train, eval, test and build in one go. `docs/slides/deck.pdf` is exported from the
deck with PowerPoint (File → Save as → PDF).

## Project structure

```text
.
├── backend/
│   ├── app/
│   │   ├── core/          all logic, no FastAPI imports (a test checks this)
│   │   │   ├── pii_guard.py       runs first; rejects a log with personal data
│   │   │   ├── schema.py          DecisionLog, extra fields forbidden
│   │   │   ├── lexicon.py         DE/EN cue words → evidence spans
│   │   │   ├── classifier.py      TF-IDF + structured features, calibrated logistic regression
│   │   │   ├── abstention.py      τ / δ rules: when to leave a log to the teacher
│   │   │   ├── flags.py           blind acceptance, ambiguous, over-confident reject
│   │   │   ├── grounding.py       evidence and paraphrase validators
│   │   │   ├── rationale.py       DE/EN template rationale (optional LLM rephrase)
│   │   │   ├── transparency.py    the EU AI Act Art. 50 label
│   │   │   ├── aggregate.py       k-anonymous class totals
│   │   │   ├── tips.py            next-lesson rules
│   │   │   ├── validation.py      teacher queue and Cohen's κ
│   │   │   └── pipeline.py        ties it together
│   │   ├── api/           thin FastAPI routes under /api
│   │   ├── llm/           optional paraphrase providers (off by default)
│   │   └── main.py        mounts /api and serves frontend/dist
│   ├── data/              framework (19 competences), synthetic logs, golden set (held out), tips
│   ├── models/            trained model, model card, tuning grid
│   ├── scripts/           generate_synthetic, train, evaluate, make_figures, classify
│   └── tests/             pytest suite
├── config/thresholds.yaml τ, δ, α, k, blind-acceptance rules
├── frontend/
│   ├── src/               React 18 + TypeScript + Tailwind + Recharts; strings in src/i18n/{en,de}.json
│   ├── site/              static product site (EN/DE) and privacy page
│   ├── public/            favicon, upload template and demo file
│   ├── e2e/               Playwright smoke, accessibility and screenshot specs
│   └── dist/              built site + dashboard (committed, so no Node is needed to run)
├── docs/
│   ├── report/            technical report (PDF + Markdown)
│   ├── slides/            deck (PPTX + PDF) and outline
│   ├── demo/              demo scripts, their templates, demo upload file
│   ├── figures/           charts and UI screenshots
│   ├── plans/             the approved plans for each work phase
│   └── UI_GUIDE.md        what every element on screen means and where its data comes from
├── reports/               metrics, coverage, zip listing, clean-room log
├── scripts/               build_report, build_slides, check_numbers, package_zip, cleanroom, smoke_api
├── tasks.py · Makefile    the task runner
├── DECISIONS.md           every non-obvious choice, by phase
├── EVIDENCE.md            command output behind every checked item
└── MASTER_CHECKLIST.md    the brief, item by item
```

## API

All routes are under `/api`. Interactive documentation is at **http://localhost:8000/docs** while the app runs.

| Method | Route | Returns |
|---|---|---|
| GET | `/health` | status, model and threshold versions, LLM provider, logs loaded, k |
| GET | `/framework` | the 19 AILit competences |
| POST | `/classify` | classify JSON logs or a CSV/JSONL upload (field `file`, at most 5000 logs) |
| GET | `/classes` | class codes and weeks |
| GET | `/classes/{class}/summary` | k-anonymous class totals (optional `?week=`) |
| GET | `/classes/{class}/tips` | next-lesson tips |
| POST | `/classes/{class}/tips/{tip}/feedback` | a useful / not useful vote |
| GET | `/transparency/system` | the transparency label (JSON, or Markdown with `?format=md&lang=de`) |
| GET | `/transparency/example` | one classified example with its evidence |
| GET | `/metrics` | the held-out metrics from `reports/metrics/metrics.json` |
| POST | `/validation/{class}/sample` | a labelling queue under throw-away item ids |
| POST | `/validation/items/{item}` | one teacher label |
| GET | `/validation/{class}/agreement` | agreement, Cohen's κ and the recommendation |

There is no route that returns anything about one pupil; a test walks the OpenAPI schema to make sure.

## Results (held-out golden set)

The model is trained on synthetic, template-generated logs, so its in-sample numbers are inflated and are **not** the
headline. The golden set is hand-written in a different style (slang, typos, mixed DE/EN) and is never used for
training or tuning. This block is generated from `reports/metrics/metrics.json` by `scripts/build_report.py`.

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

## How it works

```mermaid
flowchart LR
  A[CSV / JSONL upload<br/>or startup data] --> B[PII guard<br/>reject + redact]
  B -->|clean| C[Schema<br/>extra=forbid]
  C --> D[Cue lexicon<br/>DE/EN cues → evidence spans]
  C --> E[TF-IDF + structured features<br/>calibrated logistic regression]
  D --> F[Ensemble α·LR + (1−α)·rules]
  E --> F
  F --> G[Abstention τ, δ · flags]
  G --> H[Grounding validator]
  H --> I[Template rationale DE/EN<br/>optional LLM rephrase, validated]
  I --> J[Transparency label]
  G --> K[In-memory store]
  K --> L[k-anonymous class totals]
  L --> M[Next-lesson tips]
  L --> N[Dashboard · 4 tabs]
  K --> O[Teacher validation queue<br/>throw-away ids → κ]
```

**The model decides, the LLM only phrases.** The domain comes from the cue lexicon plus a calibrated statistical model.
If an LLM is configured, it may only rephrase the template rationale. The rephrasing is rejected, and the template
kept, if it adds a quote, a number or a competence id that is not in the evidence, or if it drops the competence id.

**It may say "not sure".** When confidence is below τ, or the two most likely domains are closer than δ, the log is left
to the teacher with the reason why. When a reason fits two domains, both are named.

**Teachers stay in charge.** On the Check tab a teacher labels ten anonymised logs with the keys 1–5. Agreement and
Cohen's κ update live. Below κ = 0.6 the tool recommends raising τ by 0.05, reviewing the cue words and retraining.
Teacher judgement always overrides. The pre-deployment protocol (two teachers, 60 real logs, go-live at κ ≥ 0.6) is in
the report.

| Real (implemented and tested) | Simulated or not yet done |
|---|---|
| PII guard, schema, classifier, abstention, flags, grounding, rationale, transparency label | All training data is **synthetic** (see the data card) |
| k-anonymous totals with complementary suppression | The golden set is hand-written by the same author (different style, held out) |
| Next-lesson tips (10 rules, DE + EN) | The German text has **not** been reviewed by a native-speaker teacher |
| Teacher validation queue and Cohen's κ (tested against scikit-learn) | **No real teachers or classes** have used it yet |
| FastAPI server, four-tab bilingual dashboard, product site, Playwright and accessibility tests | The optional LLM rephrasing is implemented but not tested against live providers |
| Offline operation, deterministic data, CI workflow | `USE_EMBEDDINGS` is reserved; no embedding backend exists |

## Privacy by design

- `DecisionLog` uses `extra="forbid"`: a `name`, `pupil_id` or any unknown column makes the row invalid. The error
  report lists field names only, never values.
- The PII guard runs **first**, on `reason` and `ai_output_excerpt`. It catches e-mails, phone numbers (including +49 and
  0-prefixed), social handles and @mentions, street addresses, pupil-age birth dates, self-stated ages,
  self-introductions, student ids, honorific + surname, and about 400 first names in a name context. A hit rejects the
  whole log, the text becomes `[ENTFERNT]`, and only a per-class counter is kept. Look-alikes such as Goethe, Python,
  Paris or Marie Curie are not flagged.
- Every dashboard cell with 1–4 logs is hidden (`k_min_group = 5`). So is every cell in a group whose total is 1–4,
  because visible zeros would reveal the hidden ones. Nested cells inherit their parent's suppression.
- There is no per-pupil endpoint. The validation queue uses throw-away item ids, never log ids. Timestamps are ISO weeks
  only. Raw logs live in process memory; SQLite holds only class-level counters, tip votes and teacher labels.
- Regulatory notes (checked 2026-12-19, see `DECISIONS.md` D0.7): EU AI Act Art. 50 (transparency) and Art. 4 (AI
  literacy); Annex III 3(b) treats evaluating learning outcomes as high-risk, so the product is deliberately class-level
  only and still needs a legal assessment before a pilot; GDPR Art. 5(1)(c), 25 and 35.

## Limitations

- The training data is synthetic, and no real class has used the tool yet.
- The golden set is small (n = 50), so the confidence intervals are wide.
- Each reason gets one primary domain, plus at most one alternative.
- The calibration target is narrowly missed on the golden set (see the table), and calibration fitted on synthetic data
  does not transfer well. The teacher loop is there to recalibrate on real labels before go-live.
- Three golden-set errors are cue-word collisions ("automatisch", "reflection", "feed").
- Light theme only.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not found, or is Python 2 | Use `py -3.11 tasks.py setup` (Windows) or `python3 tasks.py setup` (macOS / Linux). |
| PowerShell refuses to run `Activate.ps1` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activation: `tasks.py` uses `.venv` directly. |
| `Address already in use` on port 8000 | Stop the other process, or set `PORT=8001` in `.env` (or in the shell) and run `python tasks.py demo` again. |
| The dashboard says it cannot reach the server | The backend is not running: start it with `python tasks.py demo` and reload. |
| `npm not found` during setup or build | Install Node 20+. It is only needed for `build` and the browser tests; the built frontend is already in the repo. |
| Playwright says the browser is missing | Run `npx playwright install chromium` in `frontend/`. |
| Single classifications are slow with an LLM key set | Each one waits for the provider (up to 15 s, then falls back to the template). Set `LLM_PROVIDER=none` to stay offline. |
| A fresh start without saved labels or votes | Delete `backend/var/navigator.sqlite3`, or run with `NAVIGATOR_DB=:memory:`. |

## More documentation

- [`docs/UI_GUIDE.md`](docs/UI_GUIDE.md): every element on screen, what it means and which API field it comes from
- [`DECISIONS.md`](DECISIONS.md): every non-obvious choice, phase by phase
- [`EVIDENCE.md`](EVIDENCE.md) and [`MASTER_CHECKLIST.md`](MASTER_CHECKLIST.md): the brief item by item, with command output
- [`backend/data/synthetic/DATA_CARD.md`](backend/data/synthetic/DATA_CARD.md): how the synthetic data was generated
