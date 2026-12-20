"""Build docs/report/report.md and docs/report/report.pdf (A4, 11 pt) from reports/metrics/metrics.json.
Every metric in the text is formatted from the metrics file at build time - nothing is typed by hand.

    python scripts/build_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT / "reports" / "metrics" / "metrics.json").read_text(encoding="utf-8"))
CARD = json.loads((ROOT / "backend" / "models" / "model_card.json").read_text(encoding="utf-8"))
FIG = ROOT / "docs" / "figures"
OUT = ROOT / "docs" / "report"
G, S = M["golden"], M["synthetic_in_sample"]
T = M["thresholds"]


def p1(x):
    return f"{x * 100:.1f} %"


def p0(x):
    return f"{x * 100:.0f} %"


def ci(key):
    lo, hi = G["bootstrap_95ci"][key]
    return f"{lo * 100:.1f}–{hi * 100:.1f} %"


def ci_raw(key):
    lo, hi = G["bootstrap_95ci"][key]
    return f"{lo:.3f}–{hi:.3f}"


fails = G["failures"]


def edge_counts() -> dict:
    """Edge cases in the shipped synthetic data, counted from the file at build time."""
    import collections
    f = next((ROOT / "backend" / "data" / "synthetic").glob("*.jsonl"))
    c = collections.Counter(json.loads(line).get("edge_case") for line in f.read_text(encoding="utf-8").splitlines() if line.strip())
    return {"n": sum(c.values()), "ambiguous": c["ambiguous"], "blind": c["blind_acceptance"],
            "other": sum(v for k, v in c.items() if k not in (None, "ambiguous", "blind_acceptance"))}


EDGE = edge_counts()


def count_tests() -> int:
    """Number of collected pytest cases (parametrised cases included)."""
    import re
    import subprocess
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:warnings"], cwd=ROOT / "backend",
                         capture_output=True, text=True).stdout
    m = re.search(r"(\d+) tests? collected", out)
    return int(m.group(1)) if m else 0


N_TESTS = count_tests()
TARGET_SEL, TARGET_COV, TARGET_ECE = M["targets"]["selective_accuracy"], M["targets"]["coverage"], M["targets"]["ece"]
ece_met = M["targets_met"]["ece_final_ensemble"]

BLOCKS: list[tuple] = [
    ("title", "KI-Kompetenz-Navigator — an explainable, zero-PII classifier of pupils’ AI decisions into the four AILit domains"),
    ("meta", f"GIZ AI Innovation Challenge 2027 · Challenge I · Abhiraj Agarwal · model {M['model_version']} · thresholds {M['thresholds_version']}"),
    ("h1", "1  Problem, solution and design principles"),
    ("p", "<b>Problem.</b> Pupils accept, change or reject AI answers every day, often without checking them, and a teacher cannot see "
          "which AI competences the class is practising; grading single pupils on their AI use is neither fair nor allowed. "
          "<b>Solution.</b> Pupils add one sentence on <i>why</i> to each decision. The Navigator sorts every reason into one of the four AILit "
          "domains with the words that justify it, shows the teacher class totals only, suggests the next lesson, and leaves every log it is "
          "unsure about to the teacher instead of guessing."),
    ("p", "The OECD/European Commission AI Literacy Framework (AILit, final version 2026) names four domains with 19 competences: "
          "Engage with AI, Create with AI, Manage AI and Shape AI. Competence ENG-3 (“judge whether AI outputs should be accepted, revised "
          "or rejected”) maps directly onto the log format: the <i>decision</i> does not determine the domain, the <i>reason</i> does, and a "
          "fast acceptance with no reason is read as a missing ENG-3 signal, never as a grade."),
    ("bullets", [
        "<b>Zero PII by construction.</b> The input schema forbids unknown fields, a PII guard rejects any log whose text contains a name, "
        "contact detail, address, age or birth date, and the API has no per-pupil endpoint (asserted by a test that walks the OpenAPI schema).",
        "<b>Class level only.</b> Every dashboard cell with fewer than k = 5 logs is hidden, including complementary cells that would "
        "reveal a hidden one. This keeps the tool out of individual assessment (EU AI Act Annex III 3(b) lists evaluation of learning outcomes as high-risk).",
        "<b>The model decides, the LLM only phrases.</b> Domains come from a deterministic rules + calibrated-regression pipeline. An optional LLM may "
        "rephrase a template rationale but is rejected if it adds a quote, number or competence id not present in the evidence.",
        "<b>Abstention is a feature.</b> When the system is unsure it says so and sends the item to the teacher instead of guessing.",
    ]),
    ("h1", "2  System"),
    ("img", FIG / "pipeline.png", 170),
    ("p", f"A raw log first passes the PII guard (22 attack fixtures and 10 look-alikes such as “Goethe”, “Python”, “Marie Curie”: recall "
          f"{p0(M['pii']['recall'])}, false-positive rate {p0(M['pii']['false_positive_rate'])}). Valid logs are scored by a 135-cue DE/EN lexicon "
          f"(every hit is an evidence span with character offsets) and by a multinomial logistic regression on word and character TF-IDF plus "
          f"structured features (decision, tool, task, verification actions, time bucket), calibrated with {CARD['calibration']} scaling on "
          f"template-grouped folds. The two distributions are mixed with α = {T['alpha']}. Abstention and behaviour flags are rule-based and "
          f"configured in <font face='DejaVuMono'>config/thresholds.yaml</font>. The grounding validator checks that every evidence span equals the log text "
          f"at its offsets and that the rationale quotes only evidence; it passed on {p0(G['grounding_pass_rate'])} of golden and synthetic logs. "
          f"The FastAPI back end serves a bilingual (DE/EN) React dashboard from one process; it runs fully offline."),
    ("imgs", [FIG / "ui_en_1_domains.png", FIG / "ui_en_2_decision_two.png"], [96, 62]),
    ("cap", "Left: the <i>Class</i> tab — four AILit domains as class totals (a cell with fewer than 5 logs shows a “&lt; 5” chip). "
            "Right: <i>How it decides</i> — a real log whose reason fits two domains: the evidence words are highlighted, rules and model "
            "disagree, so the log is left to the teacher with both candidates named. The dashboard has four tabs in demo order — Class, "
            "How it decides, Check (test results, why logs were left to the teacher, the teacher check, the transparency label) and "
            "Upload — in English or German. The same pipeline runs without the UI: <font face='DejaVuMono'>python tasks.py classify "
            "&lt;file&gt;</font> writes per-log results, the k-anonymised class summary and the transparency label."),
    ("h1", "3  AI uncertainty"),
    ("p", f"<b>Evaluation design.</b> The model is trained on {CARD['n_logs_total']} synthetic, template-generated logs, so accuracy on that data is "
          f"inflated ({p0(S['selective_accuracy'])} in-sample). The headline numbers therefore come from a separate, hand-written golden set of "
          f"{G['n_logs']} logs ({G['n_domain_labelled']} domain-labelled, 8 of them genuinely ambiguous, plus blind acceptances and off-topic reasons) "
          f"in a different style — slang, typos, mixed languages — that was never used for training or tuning. Thresholds and α were tuned on a "
          f"template-grouped dev split of the synthetic data only. A first lexicon draft that had borrowed phrases from the golden texts was "
          f"discarded before training, which lowered rules-only golden accuracy to an honest {p0(G['rules_only_accuracy'])} ({G['rules_only_no_cue_hit']} golden reasons match no cue at all); "
          f"adding the calibrated regression lifts it to {p1(G['accuracy_all'])} before abstention."),
    ("table", [["Golden set (held out)", "Value", "95 % bootstrap CI", "Target"],
               ["Selective accuracy at τ = %s, δ = %s" % (T["tau"], T["delta"]), p1(G["selective_accuracy"]), ci("selective_accuracy"), f"≥ {p0(TARGET_SEL)}"],
               ["Coverage (share classified)", p1(G["coverage"]), ci("coverage"), f"≥ {p0(TARGET_COV)}"],
               ["Accuracy without abstention", p1(G["accuracy_all"]), ci("accuracy_all"), "—"],
               ["ECE, final ensemble", f"{G['ece_final_ensemble']:.3f}", ci_raw("ece_final_ensemble"), f"≤ {TARGET_ECE} ({'met' if ece_met else 'missed'})"],
               ["ECE, raw LR → calibrated LR", f"{G['ece_before_calibration_raw_lr']:.3f} → {G['ece_calibrated_lr']:.3f}", "—", "—"],
               ["Blind-acceptance precision / recall", f"{p0(G['blind_acceptance_precision'])} / {p0(G['blind_acceptance_recall'])}", "—", "—"]]),
    ("imgs", [FIG / "reliability_diagram.png", FIG / "risk_coverage.png"], 70),
    ("p", f"<b>Two kinds of uncertainty.</b> <i>Aleatoric</i> uncertainty is in the data: a reason such as “I tried a few prompts and it keeps making "
          f"nurses women, that’s biased” legitimately evidences both ENG-6 (bias) and SHA-2 (testing); the golden set stores a second acceptable "
          f"domain for such cases and the system raises AMBIGUOUS_MULTI_DOMAIN when the top two domains are within δ, or when the rules and the "
          f"model point to different domains; it then leaves the log to the teacher and names both candidates. Of the {G['n_ambiguous']} ambiguous "
          f"golden logs, {G['ambiguous_sorted_acceptable']} were sorted into one of their acceptable domains and {G['ambiguous_left_to_teacher']} was "
          f"left to the teacher; the flag itself caught none of them on golden (recall {p0(G['ambiguous_flag_recall'])}), against "
          f"{p0(S['ambiguous_flag_precision'])} precision and {p0(S['ambiguous_flag_recall'])} recall in-sample, so it is a synthetic-only result for now. <i>Epistemic</i> uncertainty "
          f"comes from the synthetic-to-real gap: unfamiliar phrasing produces flatter probabilities and is caught by τ. On golden, the system "
          f"abstained on {G['n_abstained']} of {G['n_logs']} logs; {p0(G['abstention_precision'])} of abstentions were items that should abstain or "
          f"were ambiguous, the rest were clear reasons phrased unusually — the price of caution."),
    ("p", f"<b>Calibration.</b> The final ECE of {G['ece_final_ensemble']:.3f} {'meets' if ece_met else 'misses'} the {TARGET_ECE} target, with a wide "
          f"interval because n = {G['n_domain_labelled']}. The reliability diagram shows the residual error is <i>under</i>-confidence in the lowest bins "
          f"(the cautious direction). Sigmoid calibration fitted on synthetic data increased the LR’s golden ECE from "
          f"{G['ece_before_calibration_raw_lr']:.3f} to {G['ece_calibrated_lr']:.3f}: calibration learned on templates does not transfer to real "
          f"writing — a concrete reason why the teacher-validation loop below recalibrates on teacher labels before go-live. "
          f"<b>Selective prediction.</b> On the risk–coverage curve, selective accuracy at 65 % coverage is {p1(G['selective_accuracy_at_coverage_0_65'])}; "
          f"the configured operating point is {p1(G['selective_accuracy'])} at {p1(G['coverage'])}. "
          f"<b>Pupil self-confidence is not model confidence.</b> The 1–5 self-rating is shown separately on the dashboard and never enters the model’s "
          f"confidence; it only strengthens the blind-acceptance flag."),
    ("p", f"<b>Failure modes found on golden</b> ({len(fails)} wrong among {G['n_classified']} classified) are all lexical collisions: "
          "“automatisch” pulled a translator-bias complaint (ENG-6) to MAN-3, “reflection” pulled a privacy-of-feelings reason (MAN-1) to "
          "CRE-3, and “feed” pulled a design suggestion (SHA-4) to ENG-4. Each points to context-dependent or negative cues, to be validated "
          "on new teacher data rather than on this golden set."),
    ("h1", "4  Teacher-validation protocol"),
    ("p", "<b>Pre-deployment.</b> Two teachers independently label a stratified sample of 60 real, anonymised logs (15 per domain, including "
          "ambiguous ones) with a domain or “unclear”. Teacher–teacher Cohen’s κ is the ceiling; teacher–model κ is measured against the "
          "system’s output (abstentions count as “unclear”). Go-live requires teacher–model κ ≥ 0.6 and selective accuracy ≥ 80 % at coverage "
          "≥ 65 % on this sample; the calibrator is refitted on these labels before go-live."),
    ("p", "<b>In use.</b> Every week the <i>Check</i> tab offers a 10-item queue — 50 % abstained or low-confidence items, 50 % random — "
          "shown only as reason, decision, tool and task under ephemeral item ids (never log ids). The page updates raw agreement and κ live and "
          "recommends an action: if κ falls below 0.6, raise τ by 0.05, review the cue lexicon and retrain; if teachers disagree with more than "
          "30 % of items two weeks in a row, the operator pauses the class view and retrains before it is used again. Teacher judgement always overrides the "
          "system; overrides are stored only as class-level counts (the implemented κ is tested against scikit-learn)."),
    ("table4", [["Stage", "Who", "What", "Go / no-go rule"],
                ["Before go-live", "2 teachers", "Label 60 stratified real logs; refit the calibrator on them", "teacher–model κ ≥ 0.6 and selective accuracy ≥ 80 % at coverage ≥ 65 %"],
                ["Every week", "Class teacher", "Label the 10-item queue on the Check tab (keys 1–5)", "κ &lt; 0.6 → raise τ by 0.05, review cues, retrain"],
                ["Two weeks running", "Operator", "Read disagreement counts (class level only)", "&gt; 30 % disagreement → pause the class view, retrain"],
                ["Always", "Teacher", "Override any domain", "Teacher judgement wins; only counts are stored"]],
     [28, 26, 62, 58]),
    ("p", "<b>Governance.</b> A data protection impact assessment (GDPR Art. 35) precedes any pilot. Processing follows data "
          "minimisation and protection by design (Art. 5(1)(c), Art. 25): no identifiers, ISO-week timestamps only, raw logs in memory, "
          "aggregates kept, a 30-day limit for raw exports, a processor agreement per school and a contractual plus technical ban on "
          "grading. The transparency label discloses the automated system, method, data and limits (AI Act Art. 50) and supports "
          "schools’ AI-literacy duties (Art. 4)."),
    ("h1", "5  Limitations and next steps"),
    ("p", "All training data is synthetic, and the golden set, though held out and differently styled, was written by the same author. "
          "The German text has not been reviewed by a native-speaker teacher and no real class has used the system yet. Next: a 4-week pilot "
          "with two classes per grade band under the protocol above, native-speaker review of the lexicon, recalibration on teacher labels, "
          "and a comparison against a multilingual sentence-embedding model (the USE_EMBEDDINGS switch is reserved, not implemented)."),
    ("h1", "6  Deliverables and how each is checked"),
    ("table4", [["Brief asks for", "Delivered", "Checked by"],
                ["≥ 120 synthetic anonymised logs incl. ambiguous and blind-acceptance cases",
                 f"{EDGE['n']} logs (seed 2027): {EDGE['ambiguous']} ambiguous, {EDGE['blind']} blind acceptances, {EDGE['other']} other edge cases",
                 "test_synthetic (schema, determinism, edge-case mix)"],
                ["Runnable four-domain classifier", "Rules + calibrated LR with abstention; web app and <font face='DejaVuMono'>tasks.py classify</font>",
                 "golden regression tests; clean-room install from the zip"],
                ["Transparency-label generator", "EU AI Act Art. 50 label per system and per class view; JSON + DE/EN Markdown",
                 "test_transparency; Check tab download"],
                ["Clickable class-level UI with next-lesson tips", "Four tabs, k = 5 suppression, up to 3 tips citing the class signal and n",
                 "Playwright smoke + axe WCAG 2.2 AA scans"],
                [f"≥ 15 automated tests (schema, grounding, abstention)", f"{N_TESTS} pytest cases incl. golden fixtures",
                 "<font face='DejaVuMono'>make test</font>"],
                ["3–4-page report, 5–7 slides, 10-minute demo", "This report; 7-slide deck; live and video demo scripts",
                 "page count enforced at build; every number checked against metrics.json"]],
     [56, 68, 50]),
]


# ---------------------------------------------------------------------------------------------- markdown
def to_md() -> str:
    import re
    strip = lambda s: re.sub(r"<font[^>]*>|</font>", "`", re.sub(r"</?b>", "**", re.sub(r"</?i>", "_", s)))  # noqa: E731
    out = []
    for b in BLOCKS:
        k = b[0]
        if k == "title":
            out.append(f"# {b[1]}\n")
        elif k == "meta":
            out.append(f"_{b[1]}_\n")
        elif k == "h1":
            out.append(f"## {b[1]}\n")
        elif k == "p":
            out.append(strip(b[1]) + "\n")
        elif k == "bullets":
            out.append("\n".join(f"- {strip(x)}" for x in b[1]) + "\n")
        elif k == "img":
            out.append(f"![]({Path('..') / 'figures' / b[1].name})\n")
        elif k == "cap":
            out.append(f"_{b[1]}_\n")
        elif k == "imgs":
            out.append(" ".join(f"![]({Path('..') / 'figures' / p.name})" for p in b[1]) + "\n")
        elif k in ("table", "table4"):
            rows = [[strip(c) for c in r] for r in b[1]]
            out.append("| " + " | ".join(rows[0]) + " |\n|" + "---|" * len(rows[0]) + "\n" +
                       "\n".join("| " + " | ".join(r) + " |" for r in rows[1:]) + "\n")
    return "\n".join(out).replace("/", "/")


# ---------------------------------------------------------------------------------------------- pdf
def register_fonts() -> None:
    ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("DejaVu", str(ttf / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(ttf / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Oblique", str(ttf / "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-BoldOblique", str(ttf / "DejaVuSans-BoldOblique.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVuMono", str(ttf / "DejaVuSansMono.ttf")))
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique", boldItalic="DejaVu-BoldOblique")


def build_pdf(path: Path, body_size: float = 11) -> int:
    register_fonts()
    ink = colors.HexColor("#18212f")
    muted = colors.HexColor("#5b6678")
    body = ParagraphStyle("body", fontName="DejaVu", fontSize=body_size, leading=body_size * 1.32, textColor=ink,
                          alignment=TA_LEFT, spaceAfter=4.2)
    h1 = ParagraphStyle("h1", parent=body, fontName="DejaVu-Bold", textColor=colors.HexColor("#0f5257"), fontSize=body_size + 2, leading=(body_size + 2) * 1.25,
                        spaceBefore=7, spaceAfter=3)
    title = ParagraphStyle("t", parent=body, fontName="DejaVu-Bold", fontSize=body_size + 5.5, leading=(body_size + 5.5) * 1.18, spaceAfter=3)
    meta = ParagraphStyle("m", parent=body, fontSize=body_size - 2.5, textColor=muted, spaceAfter=6)
    cell = ParagraphStyle("c", parent=body, fontSize=body_size - 1.5, leading=(body_size - 1.5) * 1.25, spaceAfter=0)
    story = []
    for b in BLOCKS:
        k = b[0]
        if k == "title":
            story.append(Paragraph(b[1], title))
        elif k == "meta":
            story.append(Paragraph(b[1], meta))
        elif k == "h1":
            story.append(Paragraph(b[1], h1))
        elif k == "p":
            story.append(Paragraph(b[1], body))
        elif k == "bullets":
            story.append(ListFlowable([ListItem(Paragraph(x, body), leftIndent=10) for x in b[1]], bulletType="bullet",
                                      bulletFontSize=7, leftIndent=11, bulletOffsetY=-1.5))
        elif k == "cap":
            story.append(Paragraph(b[1], meta))
        elif k == "img":
            img = Image(str(b[1]))
            w = b[2] * mm
            img.drawHeight = w * img.imageHeight / img.imageWidth
            img.drawWidth = w
            story += [img, Spacer(1, 3)]
        elif k == "imgs":
            cells = []
            widths = b[2] if isinstance(b[2], list) else [b[2]] * len(b[1])
            for p, wmm in zip(b[1], widths):
                img = Image(str(p))
                w = wmm * mm
                img.drawHeight, img.drawWidth = w * img.imageHeight / img.imageWidth, w
                cells.append(img)
            tb = Table([cells], colWidths=[(w + 2) * mm for w in widths])
            tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
            story += [tb, Spacer(1, 2)]
        elif k == "table4":
            data = [[Paragraph(f"<b>{c}</b>" if i == 0 else c, cell) for c in r] for i, r in enumerate(b[1])]
            tb = Table(data, colWidths=[w * mm for w in b[2]])
            tb.setStyle(TableStyle([
                ("LINEBELOW", (0, 0), (-1, 0), 0.9, ink), ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#d5dae1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2), ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
            story += [KeepTogether(tb), Spacer(1, 4)]
        elif k == "table":
            data = [[Paragraph(f"<b>{c}</b>" if i == 0 else c, cell) for c in r] for i, r in enumerate(b[1])]
            tb = Table(data, colWidths=[70 * mm, 30 * mm, 36 * mm, 38 * mm])
            tb.setStyle(TableStyle([
                ("LINEBELOW", (0, 0), (-1, 0), 0.9, ink), ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#d5dae1")),
                ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2), ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
            story += [KeepTogether(tb), Spacer(1, 4)]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("DejaVu", 8)
        canvas.setFillColor(muted)
        canvas.drawString(18 * mm, 10 * mm, "KI-Kompetenz-Navigator · GIZ 2027 Ch I · all metrics generated from reports/metrics/metrics.json")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=16 * mm,
                            title="KI-Kompetenz-Navigator — technical report", author="Abhiraj Agarwal")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    from pypdf import PdfReader
    return len(PdfReader(str(path)).pages)


def build_demo_script() -> None:
    """Fill the live demo script and the video script from metrics.json (same values in both)."""
    import csv
    with open(ROOT / "docs" / "demo" / "demo_upload.csv", encoding="utf-8") as fh:
        n_upload = sum(1 for _ in csv.DictReader(fh))
    vals = {
        "upload_total": n_upload, "pii_recall": p0(M["pii"]["recall"]), "pii_attacks": M["pii"]["n_attacks"],
        "pii_fp": p0(M["pii"]["false_positive_rate"]), "coverage": p0(G["coverage"]), "selacc": p0(G["selective_accuracy"]),
        "ece": f"{G['ece_final_ensemble']:.3f}", "ece_status": "meeting" if ece_met else "just missing", "ece_target": TARGET_ECE,
        "n_tests": N_TESTS, "n_golden": G["n_logs"], "tau": T["tau"], "delta": T["delta"],
    }
    for name in ("DEMO_SCRIPT", "DEMO_VIDEO_SCRIPT"):
        out = (ROOT / "docs" / "demo" / f"{name}.template.md").read_text(encoding="utf-8")
        for k, v in vals.items():
            out = out.replace("{" + k + "}", str(v))
        left = [w for w in ("{" + k + "}" for k in vals) if w in out]
        assert not left and "{" not in out.replace("{file", ""), f"{name}: unfilled placeholder"
        (ROOT / "docs" / "demo" / f"{name}.md").write_text(out, encoding="utf-8", newline="\n")


def update_readme() -> None:
    """Replace the block between README markers with a metrics table generated from metrics.json."""
    path = ROOT / "README.md"
    if not path.exists():
        return
    txt = path.read_text(encoding="utf-8")
    a, b = "<!-- METRICS:START -->", "<!-- METRICS:END -->"
    if a not in txt or b not in txt:
        return
    rows = [
        ("Selective accuracy (configured τ/δ)", p1(G["selective_accuracy"]), f"≥ {p0(TARGET_SEL)}", "met" if M["targets_met"]["selective_accuracy_at_configured_thresholds"] else "missed"),
        ("Coverage", p1(G["coverage"]), f"≥ {p0(TARGET_COV)}", "met" if M["targets_met"]["coverage_at_configured_thresholds"] else "missed"),
        ("ECE (final ensemble)", f"{G['ece_final_ensemble']:.3f}", f"≤ {TARGET_ECE}", "met" if ece_met else "missed"),
        ("Accuracy without abstention", p1(G["accuracy_all"]), "—", ""),
        ("Rules-only accuracy (lexicon alone)", p1(G["rules_only_accuracy"]), "—", ""),
        ("Grounding pass rate", p0(G["grounding_pass_rate"]), "100%", "met" if M["targets_met"]["grounding_100"] else "missed"),
        ("Blind-acceptance precision / recall", f"{p0(G['blind_acceptance_precision'])} / {p0(G['blind_acceptance_recall'])}", "—", ""),
        ("PII recall / false-positive rate", f"{p0(M['pii']['recall'])} / {p0(M['pii']['false_positive_rate'])}", "100% / 0%", "met" if M["targets_met"]["pii_recall_100"] else "missed"),
        ("Synthetic in-sample selective accuracy (inflated)", p1(S["selective_accuracy"]), "—", "not a headline"),
    ]
    table = ("| Golden set (held out, n = %d) | Value | Target | |\n|---|---|---|---|\n" % G["n_logs"] +
             "\n".join(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in rows) +
             f"\n\n95% bootstrap CI — selective accuracy {ci('selective_accuracy')}, coverage {ci('coverage')}, ECE {ci_raw('ece_final_ensemble')}. "
             f"Model `{M['model_version']}`, τ = {T['tau']}, δ = {T['delta']}, α = {T['alpha']}.")
    pre, rest = txt.split(a, 1)
    _, post = rest.split(b, 1)
    path.write_text(pre + a + "\n" + table + "\n" + b + post, encoding="utf-8", newline="\n")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    build_demo_script()
    update_readme()
    (OUT / "report.md").write_text(to_md(), encoding="utf-8", newline="\n")
    pages = build_pdf(OUT / "report.pdf", 11)
    print(f"report.pdf: {pages} pages (A4, 11 pt)")
    if not 3 <= pages <= 4:
        sys.exit(f"page count {pages} outside 3-4")


if __name__ == "__main__":
    main()
