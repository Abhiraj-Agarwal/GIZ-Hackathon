# Docs plan — report, slides, demo video script, readable hidden cells

Status: **done** (approved 2026-12-20). Branch: `docs/final`, stacked on `ui/english-default` (PR #4).

## What I found

| Item | State now | Problem |
|---|---|---|
| Hidden-cell marks ("< 5") | Text sits on the hatched grey texture | The texture hides the number; hard to read in the demo and in screenshots |
| Report (4 pages) | Covers problem, system, uncertainty, validation protocol, limits | Class-page caption describes the old layout; the screenshot is too small to read; §4 names the old "Teacher validation" page; charts use blue and orange; page 4 is half empty; no map from the brief's deliverables to the evidence |
| Slides (6) | Built by `scripts/build_slides.py` | Slide 2 uses the four domain colours; slide 5 shows old screens; no slide on the validation protocol; never rendered to check layout |
| Demo | `docs/demo/DEMO_SCRIPT.md` (live, table) | No page-by-page script for a recorded 10-minute video |

## Plan

1. **Readable hidden cells.** The "< 5" mark becomes a solid light-grey chip with a dashed outline and dark text;
   the hatch stays only on empty bar tracks, where there is no text. axe contrast scan must stay clean.
2. **Figures in the same style.** `make_figures.py`: grey data, one teal accent (no blue/orange); the pipeline figure
   in the same two tones. Regenerated from `metrics.json`; no number changes.
3. **Report (still 3–4 pages, A4).**
   - §1 Problem → solution in five lines, then the design principles.
   - §2 System: pipeline figure; two readable UI crops (class page, one decision with evidence) instead of one tiny
     full page; correct caption for the four tabs and the CLI.
   - §3 AI uncertainty: unchanged content, restyled charts.
   - §4 Teacher-validation protocol: named after the *Check* tab; a compact table: when → who → what → go/no-go rule.
   - §5 Limits and next steps.
   - New closing table: each brief deliverable → where it is → how it is checked (fills the empty half page).
4. **Slides (7, 16:9), grey with one accent, speaker notes in the file.**
   1 Problem · 2 Solution in three steps + the four domains (names, no colours) · 3 The model decides, the LLM only
   phrases (grounding, PII) · 4 Uncertainty: calibrated and allowed to abstain (3 numbers + charts) · 5 The dashboard:
   four tabs (screens) · 6 Teacher-validation protocol + transparency label · 7 Privacy, limits, pilot.
   Render every slide through PowerPoint to PNG and look at each one; also export `docs/slides/deck.pdf`.
5. **Demo video script** `docs/demo/DEMO_VIDEO_SCRIPT.md`, generated from a template like the live script, so every
   number comes from `metrics.json` and `check_numbers.py` covers it. Page by page (product site → Class → How it
   decides → Check → Upload → terminal), each with a time code, what is on screen, the exact clicks, the voice-over,
   and an optional caption. 10:00 in total. Plus a recording checklist (window size, zoom, fresh server, clear the
   saved language, what to cut if over time).
6. **Verify and record.** pytest, Playwright smoke + a11y, screenshots, `tasks.py docs`, `check_numbers`, package and
   clean room; DECISIONS/EVIDENCE Phase 13; commit with no co-author line; push and open a PR for you to merge.

## Out of scope
No change to the model, thresholds, metrics or data. No new numbers anywhere: everything is formatted from
`reports/metrics/metrics.json`.
