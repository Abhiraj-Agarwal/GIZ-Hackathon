# 10-minute demo video — page by page

> Generated from `DEMO_VIDEO_SCRIPT.template.md` by `scripts/build_report.py`; every number below comes from
> `reports/metrics/metrics.json` and is checked by `scripts/check_numbers.py`. The UI is in English; one short moment
> shows the German switch. For the live (unrecorded) version see `DEMO_SCRIPT.md`.

**The story in one line:** teachers cannot see how pupils judge AI answers, and must not grade single pupils; the
Navigator sorts each pupil's one-sentence reason into the four AILit domains, shows the class only, suggests the next
lesson, and hands every unsure log back to the teacher.

## Time budget

| # | Page | Time | Length |
|---|---|---|---|
| 1 | Product site — the problem and the answer | 00:00–01:10 | 1:10 |
| 2 | Class — what the teacher sees | 01:10–03:10 | 2:00 |
| 3 | How it decides — one log, explained | 03:10–05:10 | 2:00 |
| 4 | Check — can I trust it? | 05:10–07:30 | 2:20 |
| 5 | Upload — personal data never gets in | 07:30–08:30 | 1:00 |
| 6 | Terminal — the same pipeline without the UI | 08:30–09:30 | 1:00 |
| 7 | Close — limits and next step | 09:30–10:00 | 0:30 |

---

## 1 · Product site — `http://localhost:8000/` (00:00–01:10)

**On screen:** the product site, top of the page: *AI literacy dashboard for teachers*, the dashboard picture.

| Time | Action | Voice-over |
|---|---|---|
| 00:00 | Hold on the headline. | “Every day pupils accept, change or reject what an AI tells them — often without checking. A teacher has no way to see which AI competences the class is actually practising, and grading single pupils on their AI use is neither fair nor allowed.” |
| 00:20 | Scroll slowly to **The problem**, then **The solution**. | “Our answer: pupils add one sentence on *why*. The Navigator sorts every reason into one of the four domains of the OECD and European Commission AI literacy framework — Engage, Create, Manage and Shape AI — shows the teacher the class, never one pupil, and suggests the next lesson.” |
| 00:45 | Scroll to **The proof**; let the numbers sit. | “And when it is not sure, it says so. On {n_golden} hand-written test logs it never saw, it sorts {coverage} and is right on {selacc} of those. The rest goes to the teacher.” |
| 00:55 | Click **Deutsch** (top right) — the page turns German — click **English** again. | “The site and the dashboard work in English and German; the choice carries over.” |
| 01:05 | Click **Open the dashboard**. | — |

*Caption:* “Class totals only · no personal data · runs offline”

## 2 · Class — `/app/` (01:10–03:10)

**On screen:** *Class 8A-2027*, Week = *All weeks*.

| Time | Action | Voice-over |
|---|---|---|
| 01:10 | Point at the three numbers, then the line *Class totals only …*. | “One screen per job. Here: how many decision logs the class wrote, how many answers were accepted without any check, and how many logs the system left to me. Nothing on this page belongs to one pupil.” |
| 01:35 | Point along the four **Domains** bars. | “Four bars, one per AILit domain: where this class shows its AI competences.” |
| 01:50 | Click **Engage with AI** → the drawer opens. Scroll it: competences, decisions, recurring themes, the privacy line. Press **Esc**. | “Each domain opens its competences and recurring themes — grouped themes such as ‘checked a source’, never a pupil’s own words.” |
| 02:20 | Set **Class = 9C-2027**, **Week = Week 47 · 2026**. Hover a **< 5** chip. | “In a small week every cell is hidden. Fewer than five logs is too few to stay anonymous — even a zero would give away where the hidden logs are.” |
| 02:40 | Back to **Class = 8A-2027**, **All weeks**. Open **Three-source check** under **Next lesson**; click **Yes** under *Useful?*. | “Up to three activities for the next lesson. Each names the competence it trains and the class signal that triggered it — here, fast acceptances without a check. If nothing fires, it says ‘keep going’ — it never invents a weakness.” |

*Caption:* “Cells with fewer than 5 logs are hidden”

## 3 · How it decides — `/app/decides` (03:10–05:10)

**On screen:** *How it decides*, the four steps under *How one log is sorted*.

| Time | Action | Voice-over |
|---|---|---|
| 03:10 | Point at the four steps left to right. | “Every log takes four steps: a privacy filter, evidence rules in German and English, a calibrated model, and one question — is it sure enough? It needs at least {tau} for the best domain and a lead of {delta} over the next one.” |
| 03:40 | Under **See one decision**, **Sorted** is selected. Point at the highlighted words, the τ line on the bars, then the rationale. | “A sorted log. The highlighted words are the evidence; the rationale may quote only those. The model decides — a language model may at most reword the rationale, and anything it adds is rejected.” |
| 04:10 | Click **Two domains**. Point at *Left to you · Candidates: … or …*. | “This reason fits two domains, and the rules and the model disagree. So the Navigator does not guess: it hands the log to the teacher and names both candidates.” |
| 04:40 | Click **Accepted without a check**. | “A blind acceptance: fast, no reason, no check. It counts as a class signal for the next lesson — never as a mark for a pupil.” |

*Caption:* “The model decides · the LLM only phrases”

## 4 · Check — `/app/check` (05:10–07:30)

**On screen:** *Check*, the three numbers under *Tested on {n_golden} logs it never saw*.

| Time | Action | Voice-over |
|---|---|---|
| 05:10 | Point at the three numbers. | “These numbers come from hand-written logs the model never saw in training — not from this class. Right {selacc} of the time when it decides, deciding {coverage} of logs; both targets met. Calibration error is {ece}: lower is better, and where most logs sit the Navigator is right at least as often as it says.” |
| 05:45 | Point at **Why it left logs to you in 8A-2027**. | “For this class: why logs came back to me — mostly reasons too short to judge.” |
| 06:05 | Under **Check it yourself**, click **Label 10 logs**. Label five with keys **1–4**. Point at κ and the recommendation. | “Teachers stay in charge. Ten anonymised logs, labelled with the number keys. Agreement — Cohen’s kappa — updates live; below 0.6 the tool recommends raising the threshold and retraining. Teacher judgement always wins.” |
| 06:55 | Scroll to **Transparency label (EU AI Act Art. 50)**. Point at the three tiles, the red **Never use it for** line, then the two chip rows. Click **Download JSON**. | “The transparency label at a glance: how it decides, what it is for, and that the teacher stays in charge. In red, what it must never be used for — grading or ranking pupils. Then exactly what it reads, and what it never reads: no names, no pupil identifiers, no grades. It downloads as JSON or Markdown, in German and English.” |
| 07:20 | (Optional) open **Calibration charts**. | “One line per chart, with the takeaway written underneath.” |

*Caption:* “Held-out test set · teacher check · EU AI Act Art. 50 label”

## 5 · Upload — `/app/upload` (07:30–08:30)

**On screen:** *Upload logs*.

| Time | Action | Voice-over |
|---|---|---|
| 07:30 | Click **Try the demo file**. | “A new batch of {upload_total} logs from class 7B.” |
| 07:40 | Point at the three steps: *Read*, *Checked*, *Sorted* — **2** rejected for personal data. | “Two rows contain personal data — a friend’s name and an e-mail address. The privacy guard runs before anything else: those rows are rejected and never stored; only a counter remains. On our attack set it catches {pii_recall} of {pii_attacks} attacks with {pii_fp} false alarms on look-alikes such as Goethe or Python.” |
| 08:15 | Click **Open the class**. | “And the class view updates.” |

*Caption:* “Personal data is rejected before anything is stored”

## 6 · Terminal (08:30–09:30)

**On screen:** a terminal in the repo root, large font.

| Time | Action | Voice-over |
|---|---|---|
| 08:30 | Run `python tasks.py classify docs/demo/demo_upload.csv`. | “The same pipeline runs without the UI: one command writes the per-log results, the anonymised class summary and the transparency label to disk.” |
| 08:55 | Run `python tasks.py test`; wait for **{n_tests} passed**. | “{n_tests} automated tests check the schema, privacy, grounding, the abstention thresholds, k-anonymity and the API. Everything runs offline, with no API key.” |

*Caption:* “Offline · no API key · {n_tests} tests”

## 7 · Close (09:30–10:00)

**On screen:** back to the product site, or slide 7 of `docs/slides/deck.pptx`.

| Time | Action | Voice-over |
|---|---|---|
| 09:30 | Hold. | “Limits, honestly: the training data is synthetic and no real class has used it yet. Next is a four-week pilot with two teachers per grade band, using the validation protocol in our report. The KI-Kompetenz-Navigator: class-level insight into AI competence, with zero personal data. Thank you.” |

---

## Recording checklist

- **Fresh start:** `$env:LLM_PROVIDER="none"; $env:NAVIGATOR_DB=":memory:"; python tasks.py demo`, so the data and the
  validation queue start clean.
- **Browser:** a private window (no saved language, so it opens in English), 1440 × 900, zoom 100 %, bookmarks bar
  hidden. Record the browser window only; keep the terminal ready with a large font.
- **Rehearse once** without recording; the teacher-check step changes κ, so restart the server before the real take.
- **Over time?** Cut in this order: the calibration charts (4), the sparse-week step (2), the Deutsch switch (1).
- **Something on screen differs from these notes?** The UI reads live data; say what the screen shows. The test-set
  numbers on *Check* come from the same `metrics.json` as these notes.
