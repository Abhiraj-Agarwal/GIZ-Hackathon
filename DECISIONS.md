# DECISIONS.md

Every non-obvious choice and the reason for it. Newest sections are appended at the bottom.

## Phase 0 — scaffold

- **D0.1 Repo root = project root.** The spec's top folder `giz-ai-competence-navigator/` is the git repo
  root itself (no nested folder) so `git`, CI and the ZIP all share one root.
- **D0.2 Python 3.12 instead of 3.11.** Only 3.12.10 is installed on the build machine. Code uses no 3.12-only
  syntax; CI pins 3.11 to show it runs there too.
- **D0.3 `tasks.py` + thin Makefile.** GNU make is not on PATH on Windows (mingw32-make is). Every Makefile
  target delegates to `python tasks.py <target>` so the build is reproducible on any OS.
- **D0.4 pandas dropped from runtime deps.** Nothing needs dataframes; numpy + stdlib keep the install and
  ZIP smaller. scipy is pulled in by scikit-learn anyway.
- **D0.5 PDF via reportlab.** pandoc is not installed; reportlab gives exact control over the 3–4 page limit
  without a LaTeX toolchain.
- **D0.6 Framework check.** https://ailiteracyframework.org/frameworks/ read on 2026-12-19: 4 domains
  (Engage with AI, Create with AI, Manage AI, **Shape AI**), 19 competences (7/4/4/4), matching the
  prompt table. Stored as short paraphrases; `designing_ai` kept only as an alias of `SHA`.
- **D0.7 Regulatory references (verified 2026-12-19).** EUR-Lex returned an empty HTTP 202 to automated
  fetches, so the text was checked via the mirrors artificialintelligenceact.eu and gdpr-info.eu
  (unofficial). Confirmed: AI Act Art. 4 (AI literacy, applies from 2 Feb 2025), Art. 50 (transparency
  obligations, applies from 2 Aug 2026), Annex III point 3 (education; (b) *evaluating learning outcomes*
  is high-risk), Art. 5(1)(f) (emotion recognition in education prohibited; confirmed via summary only).
  GDPR Art. 5(1)(c) data minimisation, Art. 25 data protection by design/default, Art. 35 DPIA, Art. 8
  child's consent. The transparency label cites only these. **Consequence for design:** because Annex III
  3(b) makes evaluation of individual learning outcomes high-risk, the product is deliberately restricted
  to class-level, k-anonymous aggregates for lesson planning; a legal assessment is still required before
  any pilot (stated in report + label).

### Reference patterns reused (patterns, not code)
1. PRISM `AssistantResponseStatus` → explicit `ClassificationStatus` and `AbstainReason` enums instead of free strings.
2. PRISM `ANALYTICS_MIN_GROUP_SIZE=5` → `k_min_group` applied to *every* aggregate cell, returned as `{"suppressed": true}`.
3. PRISM `NO_EVIDENCE` (score `None`, never 0) → "insufficient data" states in UI/tips, never a fake zero.
4. PRISM honest README ("what's real vs mockup") → README section "Real vs simulated".
5. PRISM CLAUDE.md + master checklist + EVIDENCE.md → same three-file discipline here.
6. PRISM CI (tests + build) → lightweight `.github/workflows/ci.yml`.
7. PathForge "the graph decides, the LLM only explains" → "the model decides, the LLM only phrases".
8. PathForge evidence bundle per decision → `rationale.evidence[]` with field/span/offsets/cue_id/weight.
9. PathForge framework-free `core/` → `backend/app/core/` has no FastAPI imports (asserted by a test).
10. PathForge deterministic tie-breaking → seeded data generation, sorted outputs, stable hashes.

## Phase 1 — data & schema
- **D1.1 n = 240 (not 160).** Composition minimums alone need 162 logs; the extra 78 clear logs give the
  logistic regression more to learn from. `--n` is a target, minimums are always met. Still ≥160 as required.
- **D1.2 5 classes, not 3.** `5A-2027` and `Q1-2027` were added so all four grade bands are represented
  (a class code implies a grade band). 9C-2027 / 2026-W47 has 4 logs → the suppression demo.
- **D1.3 Golden = 50 logs.** 40 domain-labelled (10 per domain, 8 of them ambiguous with an alternative
  domain) + 6 blind acceptances + 4 should-abstain (2 empty/too short, 2 off-topic). The spec's "40 (10/domain
  incl. 8 ambiguous, 6 blind-accept, 4 should-abstain)" cannot fit 10/domain *and* 10 domain-less edge cases
  into 40, so the edge cases are additional.
- **D1.4 Golden authorship caveat.** The golden texts were hand-written by the same author as the templates,
  in a different style (slang, typos, lowercase, mixed DE/EN). Rule adopted: the lexicon is frozen before the
  first golden evaluation; any later lexicon change motivated by a golden failure is logged here.
- **D1.5 PII guard scans `reason` and `ai_output_excerpt`.** The excerpt is AI output but can still echo a
  pupil's name ("Hi Jonas, ..."). Birth-date patterns only fire for pupil-age years (2005–2022) or
  self-referential phrasing, so historical dates ("09.11.1989", "Goethe 1749") pass.
- **D1.6 Extra PII categories.** Student-ID numbers, social labels ("snap: …") and honorific + surname
  ("Frau Schneider": a teacher name is also personal data) were added beyond the spec list.
- **D1.7 `--llm-augment` not implemented.** Optional in the spec; deliberately left out to keep the dataset
  fully deterministic and offline. The provider switch exists for rationale paraphrase only.

## Phase 2 — classifier
- **D2.0 Lexicon leakage removed.** A first lexicon draft scored 97.5 % rules-only on golden because it was written
  with the golden texts in view (cues like "goes nowhere", "roast", "album cover", "jahreszahl angepasst").
  ~55 golden-derived alternatives were deleted before any model was trained; rules-only golden accuracy dropped
  to an honest 70 % (8/40 golden logs match no cue). The lexicon (135 cues) has not been changed since the first
  golden evaluation.
- **D2.1 Template-grouped dev split.** `template_id` was added to `LabeledLog` (synthetic only) so the dev split
  (25 %, GroupShuffleSplit, seed 2027) holds out whole templates. Dev still saturates (≈98–100 % accuracy) because
  the lexicon covers template phrasing — documented as a limitation.
- **D2.2 Tuning rules (dev only).** alpha = argmin dev log loss (accuracy is saturated, log loss is not) → 0.8.
  tau/delta = max dev coverage subject to dev selective accuracy ≥ 0.90, with the spec's starting values
  (tau 0.55, delta 0.15) as floors: synthetic dev has no synthetic→real gap, so it may only make thresholds
  stricter. Result: tau 0.60, delta 0.25 (written to config/thresholds.yaml by train.py).
- **D2.3 Calibration.** Sigmoid (min class < 100 ⇒ isotonic not justified). Template-grouped vs random calibration
  folds are compared on dev ECE by train.py each run. On the 240-log set random folds won (0.160 vs 0.170); on the
  final 480-log set grouped folds win (0.143 vs 0.153) and are used (see models/model_card.json).
- **D2.4 ECE target missed, reported as is.** Golden ECE of the final ensemble is 0.125 (bootstrap 95 % CI
  0.097–0.260, n = 40). The error is underconfidence in the lowest bins (cautious direction). Calibration fitted on
  synthetic data *increases* golden ECE of the LR (0.119 → 0.157): a concrete symptom of the synthetic-to-real gap.
  No post-hoc sharpening was fitted, because the only legal tuning data (dev) is saturated and would push golden
  towards overconfidence.
- **D2.5 Abstained items keep candidates only when ambiguous.** `primary_domain` is null for abstained results
  except AMBIGUOUS_MULTI_DOMAIN, where primary + secondary are shown as a candidate pair. Abstained items are never
  counted in domain distributions.
- **D2.6 Evidence weights.** Off-domain cue hits stay in the evidence list (transparency) with 0.25× weight so the
  rationale quotes the cues that support the predicted domain.
- **D2.7 Test change.** `test_rejected_logs_never_reach_classifier` monkeypatched `_classify_valid(log)`; the
  signature became `_classify_valid(row, pred)` with batching. The stub now accepts `*args` — same assertion.

## Phase 3 — API & aggregation
- **D3.1 Synthetic set raised to 480 logs.** At 240 logs most of the 19 competence cells per class fell below k=5 and
  the dashboard was mostly hatched. Edge cases now scale with n (≈8 % ambiguous, 7.5 % blind acceptance, 2 % each
  other edge type). Golden headline after retraining: 90.3 % selective accuracy at 77.5 % coverage, ECE 0.105.
- **D3.2 Between-class variation.** ~60 % of blind acceptances are placed in 8A-2027 so the ENG-3 tip has a real
  signal in one class and not in others (design choice, stated in DATA_CARD).
- **D3.3 Suppression rules.** Count cells with 1 ≤ n < k are suppressed; 0 is shown (reveals nothing). Rate cells are
  suppressed when the denominator < k. Tip rules read the same cells and never fire on a suppressed one.
- **D3.4 Validation storage.** The queue (reason text shown to the teacher) is in memory only and keyed by ephemeral
  uuid4 item ids; SQLite stores only (item id, class code, model label, teacher label, ISO week). Teacher
  disagreement ("agree": false) is stored as an override count. Model abstentions map to the label "unclear".
- **D3.5 Ambiguity requires content.** AMBIGUOUS_MULTI_DOMAIN is only set when the reason has cue hits and is not
  INSUFFICIENT_EVIDENCE / OUT_OF_SCOPE (an empty reason fits no domain, it is not "two domains").
- **D3.6 Extra endpoints.** `/api/framework` (competence catalog for UI labels), `/api/metrics` (golden metrics for
  the Uncertainty page) and `POST /api/classes/{code}/tips/{tip_id}/feedback` (class-level 👍/👎 counter).
- **D3.7 Tip threshold.** `no_verification_rate` threshold raised 0.55 → 0.65 after seeing it fire in every class;
  this is a pedagogical tuning of a tip, not of the model, and touches no reported metric.

## Phase 4 — frontend
- **D4.1 Visual direction.** Chrome in neutral slate ink; colour only on data. Domain hues are the validated
  categorical slots 1–4 (blue, orange, aqua, yellow) in fixed order and always carry a text label (two slots are
  < 3:1 on white → relief rule). Decisions (accept/change/reject) use a neutral ink ramp so they never compete with
  domain colour. One typeface (Atkinson Hyperlegible, bundled via @fontsource → works offline). Signature element:
  hidden cells use a squared exercise-book ("kariert") texture — the privacy rule is the visual identity.
- **D4.2 Complementary + inherited suppression (found via UI review).** In a 4-log week the dashboard showed
  "< 5" for ENG and 0 for the other domains, revealing where the 4 logs were. Now (a) a group whose total is 1..k−1
  hides all its cells including zeros, and (b) nested cells inherit their parent's suppression (domain → decision
  mix/competences/themes; class-week total → everything). Tests updated to assert both.
- **D4.3 Generic reasons are no evidence.** "sieht gut aus" was labelled OUT_OF_SCOPE and the rationale quoted
  "sieht"/"aus". Generic reasons now count as INSUFFICIENT_EVIDENCE, abstained rationales quote lexicon cues only, and
  LR-term evidence skips stopwords. Golden metrics unchanged (90.3 % @ 77.5 %).
- **D4.4 No dark mode.** Light theme only, to keep the build inside the time box; documented as a limitation.
- **D4.5 E2E uses the installed Chrome** (`channel: chrome`) instead of downloading Playwright browsers.

## Phase 6 — report, slides, demo
- **D6.1 Generated documents.** `scripts/build_report.py` renders report.md/report.pdf, DEMO_SCRIPT.md (from a template)
  and the README metrics block from `metrics.json`; `scripts/build_slides.py` renders deck.pptx + slides_outline.md.
  No metric is typed by hand. `scripts/check_numbers.py` extracts every percentage/decimal from README, report (md + pdf
  text), slides (pptx text + outline) and demo script and fails on any value not in metrics.json or in the documented
  protocol constants (κ 0.6, 50 %/30 % queue rules, targets). Curve arrays are excluded from the allowed set so a random
  risk–coverage point cannot "launder" an invented number (self-test in EVIDENCE.md).
- **D6.2 Claims removed during review.** The report draft claimed a UI data-quality warning and a switchable embedding
  backend; neither exists, so both statements were rewritten (protocol step / "not implemented").
- **D6.3 Fonts in the PDF.** DejaVu Sans (bundled with matplotlib) is embedded so τ, δ, κ, ≥ render; Arial in the deck
  for portability.

## Phase 7 — packaging
- **D7.1 ZIP from `git ls-files`.** Only tracked files are packaged, plus a defensive exclusion regex, so `.env`,
  `_reference/`, `node_modules/`, venvs and caches cannot slip in. The built `frontend/dist` and the trained model are
  tracked on purpose so the clean room does not need Node.
- **D7.2 Secret scan.** The spec's `grep -rE "sk-|AIza|gsk_"` also matches ordinary words ("risk-coverage"), so the scan
  uses key-shaped patterns (`sk-` + 20 chars, `AIza` + 30, `gsk_` + 20, `sk-ant-`) over every packaged file.
- **D7.3 Clean room outside the repo** (`%TEMP%/giz_cleanroom`), fresh venv from the ZIP's requirements, API keys
  stripped from the environment, server probed on port 8077; log in `reports/cleanroom_log.txt`.

## Phase 8 — UI refactor
- **D8.1 Two front ends, one origin.** The user found the dashboard generic and asked for a production-grade site using
  the installed design skills. A static product site (`frontend/site`, built with the taste-skill kit and its finish
  gate) now sits at `/`; the React dashboard moved to `/app/` (Vite `base: "/app/"`, `outDir: dist/app`, router
  `basename="/app"`). A small Vite plugin copies the site into `dist/` after the build and serves it in `npm run dev`.
  FastAPI serves `/` → site, `/app/*` → SPA fallback, and 308-redirects the old `/tips`-style paths so bookmarks keep
  working; any other unknown path is a 404 (previously everything fell back to the SPA).
- **D8.2 One design system.** Both use the dealt swap-pastels palette (ground #c3d7e5, ink #141414, muted #4a5068,
  accent #0f5257), Urbanist + DM Mono (self-hosted via @fontsource, so the offline rule holds), soft radius and the
  kit's motion rules (buttons step and press, linked cards lift 2px, reduced motion respected). Atkinson Hyperlegible
  was removed. The site's first dealt pairing (Mona Sans) failed the kit's `hero-lines` check, so the next pairing
  was taken as the skill prescribes.
- **D8.3 Chart colours.** The four domain hues are unchanged (categorical identity, validated again on the new panel
  surface #f7fbfd: all checks pass; the contrast WARN is relieved by printed counts on every mark). On the Uncertainty
  page the final system is the one highlighted series (accent), everything it is compared with is grey, so series
  colours no longer collide with domain colours.
- **D8.4 Test changes (not weakened).** The Playwright smoke and screenshot specs navigate to `/app/...` instead of
  `/...`; every assertion is unchanged. One test was added: the site's hero button opens the dashboard, and `/tips`
  redirects to `/app/tips`. During the redesign one assertion failed because a new KPI region label ("Klassensummen")
  also matched `getByLabel("Klasse")`; the label was renamed ("Kennzahlen"), the test was left as it was.
- **D8.5 Numbers on the site.** `check_numbers.py` now also scans the site's visible text. Elements marked
  `data-example` are illustrative UI mocks showing one real classifier output (e.g. a single log's confidence 0.95)
  and are skipped; the site's metric claims (77.5 %, 90.3 %, 0.105, τ 0.55, δ 0.15) are checked like the report's.
- **D8.6 Site content.** All mock data on the site was produced by running the real classifier on the synthetic 8A
  logs and the demo upload (the upload mock's 1 e-mail + 1 name drop was verified with the PII guard). The contact
  address is a stand-in on `.example`; the canonical domain is still to be set.

## Phase 9 — Simplified UI (one job per screen)

- **D9.1 Three pages instead of six.** `/app/` (Class) merges Class overview and Next lesson; `/app/decides`
  (How it decides) merges Uncertainty, Teacher validation and Transparency; `/app/upload` stays. Old URLs redirect
  in the router (`/app/tips` → `/app/`, `/app/uncertainty|validation|transparency` → `/app/decides`). The sidebar and
  the black banner are gone: three top tabs, one paper sheet per page, sections split by one rule, no cards.
  Secondary detail (competence strip, checks, confidence table, calibration charts, example, transparency label)
  sits behind one "More" disclosure each. No number, metric or suppression rule changed; the k=5 hatching is kept.
- **D9.2 Product site.** One plain column, one button, a real screenshot of the dashboard (`site/dashboard.png`)
  instead of the HTML mocks, no scroll-driven or letter animation. Claims unchanged; `check_numbers.py` passes.
- **D9.3 Demo file.** `frontend/public/demo_upload.csv` is a copy of `docs/demo/demo_upload.csv` (synthetic, two
  fake-PII rows that the guard drops) so the Upload page can offer "Try the demo file" without a backend change.
- **D9.4 Test changes (not weakened).** Smoke specs follow the new routes and labels: the KPI banner text, the six
  page headings and the validation/κ check now target the merged pages; the redirect assertions accept `/app` with or
  without a trailing slash (router `Navigate` to `/` under basename `/app`). One test was added for the demo-file
  button. All 6 pass (`npx playwright test e2e/smoke.spec.ts`). `docs/figures/ui_*.png` were not regenerated.

## Phase 10 — Production pass on the three-page dashboard (plan: `docs/plans/UI_REFACTOR_PLAN.md`)

- **D10.1 Accessibility gate.** `frontend/e2e/a11y.spec.ts` (axe-core 4.14.1, WCAG 2.2 AA tags) scans every page and
  state at 1440 and 390 px, with all "More" disclosures opened, plus two keyboard tests (drawer focus trap and return,
  decision switch on arrow keys). It runs under `npm run a11y` and is part of `npm run e2e`. Scans run with reduced
  motion and after network idle so they measure the settled page: a mid-fade frame had produced a false 4.48:1 contrast
  reading on `text-warn` (the token itself is 6.0:1 on paper, so it was not changed — the plan item "darken warn" was
  dropped on measurement).
- **D10.2 Fixes found by the gate.** Logo link and domain rows now take their accessible name from their visible text
  (sr-only prefixes instead of `aria-label`); `SuppressedMark` is a real button whose name starts with the visible
  "< 5", and plain text inside another control (`InControl` context) to avoid nested interactive elements; competence
  cells get `role="img"`; the calibration charts are labelled figures with the drawn SVG `aria-hidden` (Recharts gives
  every scatter point an unlabelled `role="img"`). The domain drawer renders in a portal, makes `#root` `inert`, traps
  Tab and returns focus to its row. Label-queue keys ignore fields, modifiers and an open dialog.
- **D10.3 "How it decides" tells the classifier's story.** New order: four-step pipeline (τ, δ and the LLM state read
  live from `/api/metrics` and `/api/health`), "See one decision", test-set results with an explicit "not your class"
  line, class abstention reasons with a scope line, teacher check, transparency label (compact card visible, full card
  behind "More"), calibration charts behind "More". No number, threshold or metric changed.
- **D10.4 No substituted examples.** The example switch offers only kinds with a real case. In the demo data no log
  carries `AMBIGUOUS_MULTI_DOMAIN`, and every `LOW_MARGIN` abstention is also "reason too short" (two domains close
  because nothing points anywhere), so showing one as "fits two domains" would mislead; a fallback to it was written,
  measured and reverted. The switch shows three kinds today and a fourth automatically when the flag fires. The
  ambiguous edge case stays visible through the class abstention reasons ("two domains almost tied") and the
  "left to you" example (rules and model disagree). `GET /api/transparency/example` gained `optional=true` (204 instead
  of 404 when a kind has no case) so the dashboard's probe does not log a console error; default behaviour unchanged.
  New API test `test_example_kinds_for_the_decision_switch`.
- **D10.5 Production polish.** Recharts moved to a lazy `CalibrationCharts` chunk loaded on first open (Decides chunk
  412.24 kB → 15.32 kB, gzip 113.35 → 5.30 kB); skeleton placeholders instead of a spinner line; a per-page error
  boundary with reload; per-page `document.title`; the class/week picker steps aside on Upload; the upload result reads
  as three pipeline steps; a header-only CSV template (`frontend/public/template.csv`); "0× · 0×" vote noise replaced by
  "No feedback yet". 53 new strings, DE and EN, no hard-coded text.
- **D10.6 Explaining the UI.** `docs/UI_GUIDE.md` (per-screen tables: what the teacher reads, which endpoint and config
  value feeds it; Mermaid data flow; keyboard and quality gates), added to `scripts/check_numbers.py`. Screenshots
  re-captured for the three-page UI; `ui_3_uncertainty_de.png` and `ui_5_transparency_de.png` (pages that no longer
  exist) replaced by `ui_3_decides_de`, `ui_3b_pipeline_de`, `ui_5_decision_{sorted,left,blind}_de`, `ui_5c_label_de`,
  `ui_8b_mobile_decides_en`. Report caption, slide 5 text, README diagram and the demo script template follow the new
  screen order; the demo script adds no number that is not in `metrics.json`.
- **D10.7 Tests.** No existing test was edited or weakened: all 6 smoke specs pass unchanged. Added: 10 axe scans,
  2 keyboard tests, 1 API test (pytest 121 → 122).
- **D10.8 Product site gate not re-opened.** The taste-skill build for `frontend/site` finished on 2026-12-19
  (`build.done.json`); the two "open" items in `gate.json` describe the pre-PR-#1 site. Starting a new gate build would
  begin a fresh site redesign loop, which this pass keeps out of scope. Lighthouse on `/` scores 100/100/100.


## Phase 11 — Final pass: brief end to end, quieter demo (2026-12-20)

Plan: `docs/plans/FINAL_PASS_PLAN.md` (approved: full plan, "grey page, one accent").

- **D11.1 The ambiguous edge case now fires.** `AMBIGUOUS_MULTI_DOMAIN` was raised only for LOW_MARGIN cases that were
  also "reason too short", so it never appeared in the demo data (D10.4). It is now also raised when the evidence
  rules and the model point to different domains and the log has content (not INSUFFICIENT_EVIDENCE / OUT_OF_SCOPE).
  Such a log is still left to the teacher; `Decision.alt` carries the second candidate and the pipeline reports it as
  `secondary_domain`. Class aggregates count classified logs only, so no class figure changes. Thresholds unchanged;
  the golden set was not used to design the rule (it is reported below, not tuned on).
- **D11.2 Honest metrics for it.** `evaluate.py` adds `n_ambiguous`, `ambiguous_sorted_acceptable`,
  `ambiguous_left_to_teacher`, `ambiguous_flag_precision`, `ambiguous_flag_recall` (golden and synthetic in-sample).
  On golden the flag catches none of the ambiguous logs (it fires once, on a clear one); most golden ambiguous logs
  are sorted into an acceptable domain anyway. The report says so and calls the flag a synthetic-only result for now.
- **D11.3 Standalone classifier.** `backend/scripts/classify.py` + `python tasks.py classify <file> [out]` (and
  `make classify FILE=…`): per-log `results.jsonl`, k-anonymised `class_summary.json` with tips, transparency label
  (JSON, DE/EN Markdown). PII rows leave no trace in any output (`tests/test_classify_cli.py`, 3 tests).
  `reports/classify/` is git-ignored.
- **D11.4 Less colour.** One accent (teal `#0f5257`) for actions and the single highlighted value; data in dark grey;
  grey page, white sheets. The four domain colours, swatches, the per-row decision split and the red "prohibited use"
  text are gone; domains are told apart by name. Evidence words keep one pale marker colour. The product site and
  privacy page use the same grey and drop the four-colour legend.
- **D11.5 Four tabs, one job each, in demo order.** Klasse (3 numbers, privacy line, domain rows, next lesson closed
  until clicked) · Wie es entscheidet (pipeline + one decision per case) · Prüfen (test-set results, class abstention
  reasons, teacher check, transparency label, charts behind "More") · Hochladen. `/app/uncertainty`, `/validation`,
  `/transparency` now redirect to `/app/check`. The domain drawer drops its transparency card and ends with the
  "no individual grading" line instead.
- **D11.6 Product site tells problem → solution → proof.** Same claims and numbers as before (check_numbers passes);
  new `site/dashboard.png` captured by `e2e/screenshots.spec.ts`.
- **D11.7 Test edits (rule 6), all path moves, none weakened.** Smoke: "teacher validation updates kappa" now opens
  `/app/check` (the queue moved there); the redirect assertion `/app/validation` now expects `/app/check`; the
  language test also visits `/app/check`. a11y: the decides scan is split into a decides scan and a check scan (the
  same states are scanned: all disclosures open, validation queue open); the keyboard test's second case is now
  "Zwei Bereiche", because in the demo data the "left to you" example and the "two domains" example are the same log
  and the switch shows it once. The drawer assertion ("Keine Einzelbewertung") is unchanged and now matches the
  drawer's own privacy line. Added: 3 abstention tests, 3 CLI tests (pytest 122 → 128).


## Phase 12 — English by default, language button top right (2026-12-20)

- **D12.1 English is the default** on the dashboard (`initialLang` falls back to `en`, `index.html` `lang="en"`) and the
  product site. The switch is a visible button with a globe icon at the top right of both: it reads *Deutsch* in
  English and *English* in German. Both use the same `localStorage` key (`lang`), so a choice made on the site carries
  into the dashboard and survives a reload. "Dutch" in the request was read as German (*Deutsch*), the product's
  second language; no Dutch (Nederlands) translation was added.
- **D12.2 Product site in German.** Every section has a German twin (`.en` / `.de`, picked before first paint so
  nothing flashes), with its own ids, a German title and a German dashboard picture (`site/dashboard_de.png`,
  lazy-loaded). The privacy page stays English and the German footer says so.
- **D12.3 check_numbers reads German decimals.** `DEC` now matches `0,105` as well as `0.105` (normalised before the
  lookup), so the German copy's numbers are checked too: 158 → 164 numbers. Self-test: changing the German
  calibration error to `0,042` → UNTRACEABLE, exit 1; restored byte for byte.
- **D12.4 Header spacing.** The longer German tabs plus the button left only ~50 px at 1440 px, and one capture
  wrapped; the header gap is 20 px below `xl` and 28 px from `xl` up.
- **D12.5 Test edits (rule 6), none weakened.** The German-label specs now start the tab in German once
  (`e2e/lang.ts`, applied on the first load only so the toggle still works), exactly as a teacher who chose
  *Deutsch* would. "product site at / links into the dashboard" now expects the English dashboard heading, because that
  is the new default. Added: "opens in English; the top-right button switches to German and the choice is kept" and
  "product site switches to German top right, and the dashboard follows"; the site a11y scan now covers EN and DE.

## Phase 13 — Documentation, demo video script, readability pass (2026-12-20)
- **D13.1 "< 5" readable.** The hidden-cell chip has no texture: light grey, dashed edge, dark text. Bar lists keep an
  empty track for a hidden row; the chip alone says why.
- **D13.2 Larger text.** Tailwind xs/sm/base moved one step up (13/15/17 px), every arbitrary size +1 px, chart labels
  14 px, product site +1 px. The header keeps one row from 1280 px (nav padding and gaps tightened); between 1024 and
  1280 px the class/week picker moves to a second row. Checked: no horizontal overflow at 390 px on any page, EN and DE.
- **D13.3 Simpler detail.** The 19-cell strip with squared-paper cells became four named bar lists (one per domain, one
  shared scale), in the same bar style as every other list. "No check" is the one teal row. Footnote removed.
- **D13.4 ECE on screen.** The dashboard and slide show ECE with "lower is better · 0 is perfect" instead of an orange
  "missed" line, which read as a product failure for a 0.005 gap. The target and its outcome stay in README, report
  table and speaker notes, so nothing is hidden.
- **D13.5 Transparency label as a scorecard.** Header with system and version, three icon tiles (how it decides, what
  it is for, who stays in charge), one red "Never use it for" line, inputs read / never read as chips. Technical
  details, limits and legal notes moved behind "More" as spec tiles and two lists. Same fields, nothing dropped.
- **D13.6 One line per chart.** Dashboard and report figures drop the comparison series (raw LR, synthetic
  in-sample); a one-sentence takeaway under each dashboard chart, checked against the golden bins. The raw-LR ECE
  stays in the report table.
- **D13.7 Tests.** No test edited in this phase.

## Phase 14 — Repo cleanup and setup guide (2026-12-21)
Plan: `docs/plans/CLEANUP_PLAN.md` (approved: full plan).
- **D14.1 Startup with an LLM key.** With a provider and key in `.env`, the startup load of 480 demo logs sent one
  paraphrase call per classified log and language, so the server took minutes to answer. `Engine.classify_records` now
  takes `paraphrase=`; the startup load passes `False` (templates only). Single classifications and uploads still
  rephrase. New test `test_startup_load_never_calls_the_llm`. Startup with Gemini configured: about 6 s.
- **D14.2 `.env` settings honoured.** `K_MIN_GROUP` and `PORT` were documented in `.env.example` but read from the
  process environment only. Both now go environment first, then `.env`, like the API keys.
- **D14.3 Design-kit runtime removed from the product site.** `frontend/site/assets/` held about 195 files of the
  taste-skill kit (effects, UI fragments, brand icons); `index.html` used none of them and `privacy.html` only for its
  base styles. `privacy.html` now carries the same inline style as `index.html` and runs no scripts. Only the
  self-hosted fonts remain; `frontend/dist` shrinks by 190 files. `.taste-skill/` state is kept.
- **D14.4 Duplicates and artefacts.** Removed `scripts/smoke_api.sh` and `scripts/package_zip.sh` (the `.py` versions
  are what `tasks.py` runs); untracked `frontend/tsconfig.tsbuildinfo`; ignored `.playwright-mcp/` and `*.log`.
  The phase plans moved to `docs/plans/`.
- **D14.5 README** rewritten as a setup guide: prerequisites, quickstart, manual setup per OS, every `.env` option,
  tabs, CLI and upload format, tests, rebuild steps, structure, API, results, privacy, limits, troubleshooting.
  The "server not reachable" message now names `python tasks.py demo` (works without make).
- **D14.6 Tests.** One test added (D14.1); none edited.
