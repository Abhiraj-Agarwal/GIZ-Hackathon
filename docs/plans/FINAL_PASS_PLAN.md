# Final pass plan — complete the brief end to end, simplify for the demo

Status: **done** (2026-12-20; see DECISIONS Phase 11, EVIDENCE Phase 11). Branch: `ui/production-pass` (after `6c45af7`).

## 1. Audit against the brief (measured on this branch)

| Brief deliverable | Status | Evidence | Gap |
|---|---|---|---|
| 120+ synthetic anonymised logs incl. ambiguous and blind-acceptance cases | Done | 480 logs; 38 ambiguous, 36 blind acceptance, 10 overconfident reject, 10 empty, 10 off-topic (`DATA_CARD.md`) | — |
| Runnable four-domain classifier | Partly | Runs inside the server (`POST /api/classify`, dashboard upload) | No standalone command: a judge cannot run "file in → results out" |
| Transparency-label generator | Partly | System label (`/api/transparency/system`, JSON/MD download); one label per result in the API | Not producible without the server |
| Clickable class-level UI with next-lesson tips | Done | Class page, drawer, tips, k=5 hiding | Too busy for a demo (section 3) |
| ≥ 15 automated tests (schema, grounding, abstention thresholds) | Done | 122 pytest + 18 Playwright | — |
| 3–4-page report: AI uncertainty + teacher-validation protocol | Done | `report.pdf` 4 pages; §3 uncertainty, §4 validation protocol | Update after the changes below |
| 5–7 slides, 10-minute demo | Done | `deck.pptx` 6 slides; `DEMO_SCRIPT.md` | Re-time to the simpler UI |

**Problem-fit finding — ambiguous edge cases.** Of the 38 ambiguous synthetic logs, 22 are sorted into one of their
two acceptable domains (correct) and 16 go to the teacher as *rules and model disagree* (`CONFLICTING_SIGNALS`).
None ever carries the `AMBIGUOUS_MULTI_DOMAIN` flag: the flag needs both top-2 model probabilities above 0.30, and
the calibrated model never splits that evenly (top-2 pairs range 0.67/0.29 … 0.94/0.03). So the system *handles*
ambiguity but never *names* it, and the brief asks for it by name.

## 2. Close the gaps (backend)

1. **Name the ambiguous case.** When rules and model point to two different domains, both above
   `conflict_min_strength` (today's `CONFLICTING_SIGNALS`), also set `AMBIGUOUS_MULTI_DOMAIN` and record the second
   domain. The sort/abstain decision, thresholds, model and every existing metric stay unchanged; only a flag and a
   secondary domain are added. Measured, not tuned, on the golden set: `evaluate.py` adds ambiguous-flag precision
   and recall to `metrics.json` (new numbers, so `check_numbers` covers them). Unit tests for the new rule.
2. **Standalone classifier + label generator:** `python tasks.py classify <file.csv|jsonl> [--out dir]` writes
   `results.jsonl` (one classification per log: domain or abstention, reasons, flags, grounded rationale),
   `class_summary.json` (k-anonymous aggregates, same as the dashboard), `transparency_label.{json,md}`. Offline, no
   server. PII rows are dropped and counted exactly as in the API. Tests: CLI output schema, PII rows absent,
   k-hiding applied.

## 3. Simplify the design for the demo

**Colour: one accent, everything else grey.**
- Neutral light-grey page and white sheet instead of the blue desk (dashboard and product site share the tokens).
- Domains lose their four hues: domain bars, swatches and legends become ink-grey; a domain is named, not coloured.
- Teal is used only for actions and for "the one thing to look at" (the chosen domain, the τ line, selected tab).
- One highlight colour for evidence words (a soft marker yellow), the same in every case.
- Hatched "< 5" stays (grey).

**Less on each screen: four tabs, one job each, in demo order.**

| Tab | Shows | Removed / moved |
|---|---|---|
| **Klasse** | Three numbers (logs · accepted without a check · left to you), four domain bars, next-lesson list (titles + why, open on click) | Decision split under each domain → drawer; drawer's transparency card → *Prüfen* |
| **Wie es entscheidet** | The four steps, then *See one decision* (Sorted · Left to you · Two domains · Accepted without a check) | Test results, teacher check, label → *Prüfen* |
| **Prüfen** | Tested on held-out logs (3 numbers), why logs were left to you, teacher check (κ), transparency label + downloads; charts behind *More* | — |
| **Hochladen** | Unchanged (three-step result) | — |

Old URLs keep redirecting (`/app/validation`, `/app/transparency` → `/app/check`).

**Product site:** a plain *Problem → Solution → Proof* order (one short paragraph each), the four-colour legend removed,
the screenshot replaced by the new Class page. Every claim stays traceable (`check_numbers.py`).

## 4. Docs, demo, package

- Screenshots, `UI_GUIDE.md`, report caption and §2/§3 text (ambiguous handling, CLI), slide 5, demo script
  (re-timed to the four tabs, plus a 20-second terminal step running `tasks.py classify`).
- `python tasks.py package` (submission zip) and `python scripts/cleanroom.py` (fresh-clone run) at the end.

## 5. Verify and record

pytest, Playwright smoke + accessibility (all 10 scans and 2 keyboard tests), `check_numbers`, Lighthouse, clean-room
run. Smoke tests whose path or label changes (the validation test moves to `/app/check`) are edited and logged in
DECISIONS.md per rule 6 — none weakened. DECISIONS.md Phase 11, EVIDENCE.md with output. One commit on this branch,
pushed.

## Out of scope

Classifier model, thresholds and the sort/abstain decision; the k=5 rule; the PII guard; no per-pupil view.
