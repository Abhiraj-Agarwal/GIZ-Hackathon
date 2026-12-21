# Repo cleanup and README plan (2026-12-21)

Status: **done** (approved 2026-12-21). Branch: `chore/cleanup`, stacked on `docs/final` (PR #5). Merge order: #4 → #5 → this.

1. **Startup fix (done, tested).** With an LLM key in `.env`, startup sent one LLM call per demo log and took minutes.
   The startup demo load now keeps template rationales; single classifications and uploads still use the LLM.
   New test: `test_startup_load_never_calls_the_llm`.
2. **Drop the unused design-kit runtime from the product site.** `frontend/site/assets/` holds ~195 files of the
   taste-skill kit (effects, UI fragments, brand icons). `index.html` uses none of them; only `privacy.html` loads
   `system.css/js`. Make `privacy.html` self-contained (same inline style as `index.html`; it stays English-only, as before), keep
   `assets/fonts/`, delete the rest from `site/` and from the committed `frontend/dist/`. `.taste-skill/` state is kept.
3. **Remove duplicates and build artefacts.** `scripts/smoke_api.sh` and `scripts/package_zip.sh` (the `.py` versions
   are what `tasks.py` runs); untrack `frontend/tsconfig.tsbuildinfo`; ignore `.playwright-mcp/` and local logs.
4. **Tidy docs.** Move the three process plans (`UI_REFACTOR_PLAN`, `FINAL_PASS_PLAN`, `DOCS_PLAN`) to `docs/plans/`
   and fix their references.
5. **Rewrite README** with a full setup guide: prerequisites, quickstart, manual setup per OS, `.env` options,
   running the dashboard and the CLI, tests (pytest, Playwright, accessibility), rebuilding data, model and docs,
   packaging, project structure, API endpoints, results, privacy, limits and troubleshooting. Fix stale facts
   (four tabs, seven slides, Check tab, bilingual site).
6. **Check the other files** (MASTER_CHECKLIST, UI_GUIDE, CLAUDE.md) for stale facts.
7. **Verify and ship.** pytest, Playwright smoke + a11y, `tasks.py docs`, package + clean room; DECISIONS/EVIDENCE
   Phase 14; commit with no co-author line; push; PR.
