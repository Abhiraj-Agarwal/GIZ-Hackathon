# KI-Kompetenz-Navigator — an explainable, zero-PII classifier of pupils’ AI decisions into the four AILit domains

_GIZ AI Innovation Challenge 2027 · Challenge I · Abhiraj Agarwal · model ailit-lrcal-2026-12-19-29ef0f78 · thresholds thr-2026.12.1_

## 1  Problem and design principles

When pupils use AI at school they constantly decide whether to **accept, change or reject** an output. Those decisions — and above all the one-sentence reasons behind them — show which AI competences a class is practising. The OECD/European Commission AI Literacy Framework (AILit, final version 2026) names four domains with 19 competences: Engage with AI, Create with AI, Manage AI and Shape AI. Competence ENG-3 (“judge whether AI outputs should be accepted, revised or rejected”) maps directly onto the log format, which is why it is the anchor of the design: the _decision_ does not determine the domain, the _reason_ does, and a fast acceptance with no reason is read as a missing ENG-3 signal, never as a grade.

- **Zero PII by construction.** The input schema forbids unknown fields, a PII guard rejects any log whose text contains a name, contact detail, address, age or birth date, and the API has no per-pupil endpoint (asserted by a test that walks the OpenAPI schema).
- **Class level only.** Every dashboard cell with fewer than k = 5 logs is hidden, including complementary cells that would reveal a hidden one. This keeps the tool out of individual assessment (EU AI Act Annex III 3(b) lists evaluation of learning outcomes as high-risk).
- **The model decides, the LLM only phrases.** Domains come from a deterministic rules + calibrated-regression pipeline. An optional LLM may rephrase a template rationale but is rejected if it adds a quote, number or competence id not present in the evidence.
- **Abstention is a feature.** When the system is unsure it says so and sends the item to the teacher instead of guessing.

## 2  System

![](..\figures\pipeline.png)

A raw log first passes the PII guard (22 attack fixtures and 10 look-alikes such as “Goethe”, “Python”, “Marie Curie”: recall 100 %, false-positive rate 0 %). Valid logs are scored by a 135-cue DE/EN lexicon (every hit is an evidence span with character offsets) and by a multinomial logistic regression on word and character TF-IDF plus structured features (decision, tool, task, verification actions, time bucket), calibrated with sigmoid scaling on template-grouped folds. The two distributions are mixed with α = 0.8. Abstention and behaviour flags are rule-based and configured in `config/thresholds.yaml`. The grounding validator checks that every evidence span equals the log text at its offsets and that the rationale quotes only evidence; it passed on 100 % of golden and synthetic logs. The FastAPI back end serves a bilingual (DE/EN) React dashboard from one process; it runs fully offline.

![](..\figures\ui_1_overview_de.png)

_Class page (8A-2027, all weeks): a one-line class summary, four domain rows with their decision mix (hatched = fewer than 5 logs, hidden) and next-lesson tips; the 19-competence strip, checks and pupil self-confidence sit behind one “More” line. Four tabs in demo order: Class; How it decides (the four-step pipeline and one real decision per case with its evidence); Check (test-set results, why logs were left to the teacher, the teacher check, the transparency label); Upload. The same pipeline runs without the UI: python tasks.py classify &lt;file&gt; writes per-log results, class summaries and the transparency label to disk._

## 3  AI uncertainty

**Evaluation design.** The model is trained on 480 synthetic, template-generated logs, so accuracy on that data is inflated (100 % in-sample). The headline numbers therefore come from a separate, hand-written golden set of 50 logs (40 domain-labelled, 8 of them genuinely ambiguous, plus blind acceptances and off-topic reasons) in a different style — slang, typos, mixed languages — that was never used for training or tuning. Thresholds and α were tuned on a template-grouped dev split of the synthetic data only. A first lexicon draft that had borrowed phrases from the golden texts was discarded before training, which lowered rules-only golden accuracy to an honest 70 % (8 golden reasons match no cue at all); adding the calibrated regression lifts it to 87.5 % before abstention.

| Golden set (held out) | Value | 95 % bootstrap CI | Target |
|---|---|---|---|
| Selective accuracy at τ = 0.55, δ = 0.15 | 90.3 % | 79.3–100.0 % | ≥ 85 % |
| Coverage (share classified) | 77.5 % | 65.0–90.0 % | ≥ 65 % |
| Accuracy without abstention | 87.5 % | 77.5–97.5 % | — |
| ECE, final ensemble | 0.105 | 0.089–0.241 | ≤ 0.1 (missed) |
| ECE, raw LR → calibrated LR | 0.118 → 0.147 | — | — |
| Blind-acceptance precision / recall | 100 % / 100 % | — | — |

![](..\figures\reliability_diagram.png) ![](..\figures\risk_coverage.png)

**Two kinds of uncertainty.** _Aleatoric_ uncertainty is in the data: a reason such as “I tried a few prompts and it keeps making nurses women, that’s biased” legitimately evidences both ENG-6 (bias) and SHA-2 (testing); the golden set stores a second acceptable domain for such cases and the system raises AMBIGUOUS_MULTI_DOMAIN when the top two domains are within δ, or when the rules and the model point to different domains; it then leaves the log to the teacher and names both candidates. Of the 8 ambiguous golden logs, 7 were sorted into one of their acceptable domains and 1 was left to the teacher; the flag itself caught none of them on golden (recall 0 %), against 73 % precision and 42 % recall in-sample, so it is a synthetic-only result for now. _Epistemic_ uncertainty comes from the synthetic-to-real gap: unfamiliar phrasing produces flatter probabilities and is caught by τ. On golden, the system abstained on 19 of 50 logs; 58 % of abstentions were items that should abstain or were ambiguous, the rest were clear reasons phrased unusually — the price of caution.

**Calibration.** The final ECE of 0.105 misses the 0.1 target, with a wide interval because n = 40. The reliability diagram shows the residual error is _under_-confidence in the lowest bins (the cautious direction). Sigmoid calibration fitted on synthetic data increased the LR’s golden ECE from 0.118 to 0.147: calibration learned on templates does not transfer to real writing — a concrete reason why the teacher-validation loop below recalibrates on teacher labels before go-live. **Selective prediction.** On the risk–coverage curve, selective accuracy at 65 % coverage is 92.3 %; the configured operating point is 90.3 % at 77.5 %. **Pupil self-confidence is not model confidence.** The 1–5 self-rating is shown separately on the dashboard and never enters the model’s confidence; it only strengthens the blind-acceptance flag.

**Failure modes found on golden** (3 wrong among 31 classified): all three are lexical collisions. A German complaint that the translator turned “the teacher” into “die Lehrerin” (ENG-6) was pulled to MAN-3 by the word “automatisch”; “it’s a personal reflection, a bot shouldn’t write about my feelings” (MAN-1) was read as CRE-3 because of “reflection”; and a suggestion to add a break option to the feed (SHA-4) went to ENG-4 because of “feed”. Each points to a concrete fix (context-dependent cues, negative cues) that must be validated on new teacher data, not on this golden set.

## 4  Teacher-validation protocol

**Pre-deployment.** Two teachers independently label a stratified sample of 60 real, anonymised logs (15 per domain, including ambiguous ones) with a domain or “unclear”. Teacher–teacher Cohen’s κ is the ceiling; teacher–model κ is measured against the system’s output (abstentions count as “unclear”). Go-live requires teacher–model κ ≥ 0.6 and selective accuracy ≥ 80 % at coverage ≥ 65 % on this sample; the calibrator is refitted on these labels before go-live.

**In use.** Every week the “Teacher validation” page offers a 10-item queue — 50 % abstained or low-confidence items, 50 % random — shown only as reason, decision, tool and task under ephemeral item ids (never log ids). The page updates raw agreement and κ live and recommends an action: if κ falls below 0.6, raise τ by 0.05, review the cue lexicon and retrain; if teachers disagree with more than 30 % of items two weeks in a row, the operator pauses the class view and retrains before it is used again. Teacher judgement always overrides the system; overrides are stored only as class-level counts (the implemented κ is tested against scikit-learn).

**Governance.** A data protection impact assessment (GDPR Art. 35) precedes any pilot; processing follows data minimisation and protection by design (Art. 5(1)(c), Art. 25): no identifiers, ISO-week timestamps only, raw logs held in memory, aggregates kept; a 30-day retention limit for raw exports, a processor agreement with each school, and a contractual plus technical ban on use for grading. The transparency label shown in the app discloses the automated system, method, data and limits (AI Act Art. 50) and supports schools’ AI-literacy duties (Art. 4). Article references were checked against consolidated mirrors of the official texts.

## 5  Limitations and next steps

All training data is synthetic and the golden set, though held out and differently styled, was written by the same author. The German text has not been reviewed by a native-speaker teacher, the system has not yet been used by real teachers, and each reason gets one primary (plus one alternative) domain although real reasoning is often richer. Next: a 4-week pilot with two classes per grade band, the pre-deployment protocol above, native-speaker review of the lexicon, recalibration on teacher labels, and a comparison against a multilingual sentence-embedding model (planned; the USE_EMBEDDINGS switch is reserved but not implemented in this build).
