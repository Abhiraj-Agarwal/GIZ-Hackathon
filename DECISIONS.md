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
