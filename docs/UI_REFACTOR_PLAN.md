# UI refactor plan — production pass on the three-page dashboard

Status: **done** (approved 2026-12-20; see DECISIONS.md Phase 10 and EVIDENCE.md). Changes against this plan: "darken warn" dropped on measurement (D10.1); a fourth "two domains" example only appears when a real case exists (D10.4); the product-site gate was not re-opened (D10.8). Base: `main` at `8123ec4` (PR #1 "Simplify the UI" merged).

## Goal

A teacher, a judge in a 10-minute demo, and an auditor should each be able to see, in the UI and without
being told, every part of the Challenge I brief:

| Brief asks for | Where it must be visible after this pass |
|---|---|
| Four-domain classifier over anonymised accept/change/reject logs | Class page: four domain rows; How it decides: the pipeline line |
| Grounded rationales | How it decides → "See one decision": reason with evidence spans highlighted, rationale text, probabilities against τ |
| Abstention flags | "See one decision" → *Left to you* and *Two domains* cases; "Why it left logs to you" bars |
| Ambiguous and blind-acceptance edge cases | "See one decision" → *Two domains* and *Accepted without a check* cases |
| Transparency labels | How it decides → Transparency label section (visible summary + JSON/Markdown download); drawer card per view |
| Class-only teacher dashboard, no individual grading | Privacy line on every class view; k=5 hatching; no per-pupil route (unchanged) |
| Next-lesson tips | Class page → Next lesson (unchanged, small polish) |

Design stays as PR #1 set it: one paper sheet per page, sections split by one rule, no cards, three tabs,
Urbanist + DM Mono, the existing palette. No new UI library.

## What is wrong today (measured, not guessed)

1. **Accessibility scan fails 8 of 10** (`npm run a11y`, axe-core, WCAG 2.2 AA, 1440 and 390 px):
   - `label-content-name-mismatch` (serious): the logo link is labelled "Produktseite" but shows "Navigator";
     domain rows are labelled "Details zu … anzeigen" and hide their visible counts from the name.
   - `aria-prohibited-attr` (serious): `SuppressedMark` puts `aria-label` on a role-less `<span>`.
   - `color-contrast`: the `warn` text measures 4.48:1 while data loads (needs 4.5:1).
2. **Drawer has no focus trap**: Tab leaves the open dialog into the page behind it.
3. **Core deliverables sit behind "More"**: only the `classified` example is shown; the API already serves
   `abstained`, `ambiguous` and `blind` (`/api/transparency/example?kind=`) and the UI never asks for them.
4. **Scope is mixed on How it decides**: test-set figures (50 held-out logs) sit next to class figures with
   nothing telling them apart.
5. **Recharts loads on page entry**: `Decides` chunk is 412 kB (113 kB gzip) though charts open only on "More".
6. **Stale figures**: `docs/figures/ui_*.png` (used by `report.md`, slides and `DEMO_SCRIPT.md`) still show
   the six-page UI (D9.4).
7. Small: no per-page `document.title`; the class/week picker shows on Upload where it does nothing;
   "0× hilfreich · 0× nicht hilfreich" noise; the label-queue key listener runs even when focus is in a field.

## Phases

### Phase 1 — Accessibility and robustness (no visual change)
- Logo link: accessible name starts with the visible "Navigator" (sr-only suffix for "product site").
- Domain row: name = visible domain name + counts; "open details" moves to an sr-only suffix.
- `SuppressedMark`: becomes a focusable `<button type="button">` whose name contains the visible "< 5",
  with the k-anonymity explanation wired through `aria-describedby` to the tooltip.
- `warn` token darkened until it clears 4.5:1 on paper *and* on the loading tint, with margin.
- Drawer: focus trap, background `inert`, focus returns to the row (already returns; keep).
- Label queue: ignore keys while focus is in an input, select or textarea, or the queue is off-screen.
- Exit: `npm run a11y` → 10/10 green at 1440 and 390 px.

### Phase 2 — Make the brief visible (How it decides, re-ordered as the classifier's story)
1. **How one log is sorted** — one line, four steps: *Privacy filter → Evidence rules → Calibrated model →
   Sure enough? sort : leave to you*. τ and δ are read from `/api/metrics` → `thresholds`; no new numbers.
2. **See one decision** — a four-way switch over the existing example endpoint:
   *Sorted · Left to you · Two domains · Accepted without a check*. Each shows the anonymised log fields,
   the reason with evidence spans highlighted (`EvidenceText`), probability bars with the τ marker
   (`ProbBars`), the rationale sentence, and the flags in plain words. This replaces the hidden
   "Eine Zuordnung, erklärt" disclosure.
3. **Tested on 50 held-out logs** — the three stats, with an explicit scope line so they are not read as
   class figures.
4. **Why it left logs to you in {class}** — unchanged bars, scope line added.
5. **Check it yourself** — teacher validation queue and κ, unchanged in behaviour.
6. **Transparency label** — a short visible summary (model, decides with, language model, hidden below,
   tested on) plus the two downloads; the full card stays behind "More". Calibration charts stay behind "More".

Class page (light touch): "left to you" in the lead links to the reasons section; tip feedback counts hidden
while both are zero. Upload: picker hidden; after a result, a three-step trace (read → dropped for personal
data → sorted / left to you) above the existing table; a link to download a blank CSV template with the
accepted columns.

### Phase 3 — Production polish
- Recharts split into its own lazy chunk loaded on first "More" open; report the chunk sizes before/after.
- Skeleton placeholders shaped like the final layout instead of the spinner line (no layout shift).
- Per-route error boundary with retry; per-page `document.title` in DE/EN (WCAG 2.4.2).
- All new strings in `de.json` and `en.json`; no hard-coded text.

### Phase 4 — Explain the UI
- `docs/UI_GUIDE.md`: one screenshot per screen (DE, plus EN and 390 px), what the teacher sees, which
  endpoint feeds it, which `config/thresholds.yaml` value drives it, what is never shown and why; a Mermaid
  diagram of the data flow (upload → PII guard → rules + model → abstain or sort → class aggregates, k=5).
- Regenerate `docs/figures/ui_*.png` for the three-page UI via `e2e/screenshots.spec.ts`; update the
  references in `docs/report/report.md`, `scripts/build_slides.py` and `docs/demo/DEMO_SCRIPT.md`.
- Re-time the demo script to the new screen order (10 minutes).

### Phase 5 — Verify and record
- `pytest -q`, `npm run build`, `npx playwright test e2e/smoke.spec.ts e2e/a11y.spec.ts`,
  `scripts/check_numbers.py`, the existing `make check`.
- Lighthouse performance and accessibility on `/app/` and `/app/decides` via the Chrome DevTools MCP.
- Manual keyboard pass: every control reachable, visible focus, Escape closes, focus returns.
- `DECISIONS.md` Phase 10 entries (D10.x), `EVIDENCE.md` with command output; smoke tests updated only for
  renamed labels and logged per rule 6 — never weakened.

## Out of scope

No change to classifier logic, thresholds, metrics, the k=5 rule, the API surface or the PII guard.
No per-pupil view. No new component library. The product site is left as PR #1 made it, apart from
closing its two open taste-skill gate checks.

## Risks

- Smoke tests assert German labels; any renamed string means a test edit, logged in DECISIONS.md.
- `check_numbers.py` scans docs: the UI guide will only quote numbers already in `metrics.json`.
- The four example kinds depend on the demo data; the endpoint returns 404 when a kind is absent, so each
  switch position gets an empty state instead of an error.
