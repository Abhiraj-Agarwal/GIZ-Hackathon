# UI guide — what each screen shows and how it works

The dashboard lives at `/app/` and has four tabs, one job each, in the order of the demo. English is the default; the *Deutsch* / *English* button top right (on the product site and in the dashboard; the choice is shared)
switches language. The tables below name the German labels, as in the demo. Everything a page shows is a class-level aggregate from the API: there is no page, export or
endpoint that shows one pupil. The design is deliberately quiet: a grey page, white sheets, dark-grey data and one
accent colour (teal) for actions and the single highlighted value; domains are told apart by name, not by colour.

Screenshots are regenerated with `cd frontend && SCREENSHOTS=1 npx playwright test e2e/screenshots.spec.ts`
(writes `docs/figures/ui_*.png`, the English crops `ui_en_*.png` used by the report and slides, and the product site's two dashboard pictures). No number in this guide is typed by hand: thresholds come from
`config/thresholds.yaml`, results from `reports/metrics/metrics.json`, and the UI reads both from the API at runtime.

## How a log becomes a screen

```mermaid
flowchart LR
  U[CSV / JSONL upload] --> P{PII guard}
  P -- name, email, phone,<br/>birth date --> X[Row dropped<br/>only a class counter kept]
  P -- clean --> R[Evidence rules<br/>DE/EN lexicon]
  R --> M[Calibrated logistic regression]
  M --> D{Sure enough?<br/>top ≥ τ, lead ≥ δ,<br/>evidence, rules = model}
  D -- yes --> S[Sorted into a domain<br/>+ grounded rationale]
  D -- no --> A[Left to the teacher<br/>+ abstention reasons]
  S --> G[Class aggregates<br/>cells under k hidden]
  A --> G
  G --> C[Klasse]
  S --> H[Wie es entscheidet]
  A --> H
  G --> K[Prüfen]
  S --> T[Transparency label]
  T --> K
```

τ = 0.55 and δ = 0.15 (`config/thresholds.yaml`); k = 5 (`k_min_group`). The optional language model can only
reword a finished rationale and is off by default (`LLM_PROVIDER=none`); a rewording that adds anything the
evidence does not contain is rejected (`grounding.validate_paraphrase`).

## Shared frame

| Element | What it does |
|---|---|
| Tabs *Klasse · Wie es entscheidet · Prüfen · Hochladen* | One page per job. Old URLs redirect: `/app/tips` → Klasse; `/app/uncertainty`, `/app/validation`, `/app/transparency` → Prüfen. |
| *Klasse* and *Woche* pickers | Scope every class figure. Hidden on Upload, which does not depend on them. Last class is remembered in `localStorage`. |
| **< 5** chips (dashed outline; the bar beside it stays empty) | A cell with fewer than k logs is hidden, and so are cells that would let you work it back out. Focus or hover shows why. |
| Language button (top right) | *Deutsch* in English, *English* in German. Stored in `localStorage` (`lang`), shared by the product site and the dashboard. |
| *Mehr* lines (+/–) | Secondary detail stays closed until asked for. Heavy content (charts) loads only on first open. |

## 1 · Klasse (Class) — `/app/`

![Class page](figures/ui_1_overview_de.png)

| Part | What the teacher reads | Source |
|---|---|---|
| Title and three numbers | Logs, accepted without a check, left to you | `GET /api/classes/{class}/summary` |
| Privacy line | "Class totals only. Cells with fewer than k logs are hidden." | `k_min_group` |
| Domain rows | Count and share bar per AILit domain; the row opens the drawer | `summary.domains` |
| Domain drawer (click a row) | The domain's competences, accept / change / reject split, recurring cue themes (never pupil text), and the no-individual-grading line | `summary.domains[d]` |
| *Nächste Stunde* | Up to three activities, closed until clicked, each naming the class signal and *n* that triggered it, minutes, materials, the competence trained; *Hilfreich?* records teacher feedback | `GET /api/classes/{class}/tips`, `POST …/tips/{id}/feedback` |
| *Mehr: 19 Kompetenzen …* | The 19 competences as four named bar lists (one per domain, one shared scale), how pupils checked AI output (*keine Prüfung* in teal), pupil self-confidence against decision | `summary.competence_strip`, `verification_mix`, `self_confidence_vs_decision` |

![Domain drawer](figures/ui_1b_drawer_de.png)
![A sparse week: everything hidden](figures/ui_1c_suppressed_de.png)

## 2 · Wie es entscheidet (How it decides) — `/app/decides`

This page is the classifier explained in the order a log travels through it, and one real log per case.

![How it decides](figures/ui_3_decides_de.png)

| Section | What it shows | Source |
|---|---|---|
| *So wird ein Protokoll zugeordnet* | The four steps, with τ and δ filled in live, and whether a language model is on | `GET /api/metrics` → `thresholds`, `GET /api/health` → `llm_provider` |
| *Eine Entscheidung ansehen* | One real log per case — *Zugeordnet*, *Zwei Bereiche*, *An Sie übergeben*, *Ohne Prüfung angenommen*: its anonymised fields, the reason with evidence words highlighted, the outcome and why, domain probabilities against the τ line, and the rationale the system wrote | `GET /api/transparency/example?kind=` |

*Zwei Bereiche* is a log flagged `AMBIGUOUS_MULTI_DOMAIN`: the top two domains are within δ, or the evidence rules and
the model point to different domains. Such a log is left to the teacher, and the outcome names both candidates. The
switch never substitutes a case: a kind the API has no real example for is not offered, and two kinds that resolve to
the same log are shown once.

![Sorted](figures/ui_5_decision_sorted_de.png)
![Two domains, left to the teacher](figures/ui_5_decision_left_de.png)
![Accepted without a check](figures/ui_5_decision_blind_de.png)

## 3 · Prüfen (Check) — `/app/check`

Everything a teacher or reviewer needs to decide whether to trust the classifier.

![Check](figures/ui_3c_check_de.png)

| Section | What it shows | Source |
|---|---|---|
| *Getestet mit … Protokollen* | Selective accuracy and coverage against their targets, and calibration error with “lower is better”, on the held-out golden set — explicitly *not* the class. The ECE target and its outcome stay in the report and README | `metrics.golden`, `metrics.targets` |
| *Warum er Ihnen … überlassen hat* | Abstention reasons for the selected class and week | `summary.abstention_by_reason` |
| *Selbst prüfen* | Teacher labels 10 anonymised logs with keys 1–5; Cohen's κ and a recommendation update after each | `POST /api/validation/{class}/sample`, `POST /api/validation/items/{id}`, `GET …/agreement` |
| *Transparenzhinweis* | The EU AI Act Art. 50 label as a scorecard: three icon tiles (how it decides, what it is for, who stays in charge), one red *Nie verwenden für* line, inputs read and never read as chips; JSON and Markdown download; technical details, limits and legal notes behind *Mehr* as spec tiles and two short lists | `GET /api/transparency/system` |
| *Kalibrierungsdiagramme* | Reliability curve and risk–coverage curve (loaded on first open) | `metrics.golden.reliability_bins`, `risk_coverage` |

![Teacher check](figures/ui_4_validation_de.png)
![Transparency label](figures/ui_5c_label_de.png)

## 4 · Hochladen (Upload) — `/app/upload`

![Upload](figures/ui_6_upload_de.png)

Drop or choose a `.csv` / `.jsonl` export (or *Demo-Datei testen*). The result reads as the pipeline saw the batch:
**01 Gelesen** (rows), **02 Geprüft** (dropped for personal data, invalid rows with the field that failed),
**03 Zugeordnet** (sorted, left to you). *Klasse öffnen* jumps to the class and week named in the file. *Leere Vorlage*
downloads a header-only CSV with the accepted columns. Source: `POST /api/classify`.

### Without the UI

`python tasks.py classify docs/demo/demo_upload.csv` (or `make classify FILE=…`) runs the same pipeline from the
terminal and writes to `reports/classify/<file>/`: `results.jsonl` (one line per valid log: domain or abstention,
reasons, evidence, rationale), `class_summary.json` (the same k-anonymised class aggregates and next-lesson tips the
dashboard shows) and the transparency label as JSON and DE/EN Markdown. Rows with personal data are dropped before
anything is written; only their count appears.

## Accessibility and quality gates

| Check | Command |
|---|---|
| WCAG 2.2 AA scan (axe-core) of every page and state, 1440 and 390 px, with all *Mehr* sections open; keyboard tests for the drawer focus trap and the decision switch | `cd frontend && npm run a11y` |
| Behaviour (drawer, suppression, language, redirects, validation κ, PII upload) | `cd frontend && npx playwright test e2e/smoke.spec.ts` |
| Every number in docs matches `metrics.json` (this guide included) | `python scripts/check_numbers.py` |

Keyboard: every control is reachable with Tab; the drawer keeps focus inside and returns it to its row on Esc; the
decision switch moves with the arrow keys; keys 1–5 label in *Selbst prüfen* only while that queue is open.
