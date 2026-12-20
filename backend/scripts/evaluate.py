"""Evaluate the trained pipeline. Headline = hand-written GOLDEN set (held out).
Writes reports/metrics/metrics.json and reports/metrics/summary.md. Every number in the README,
report and slides must come from these files.

    python scripts/evaluate.py
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import framework, grounding, pipeline, rationale  # noqa: E402
from app.core.calibration_metrics import ece, risk_coverage  # noqa: E402
from app.core.paths import GOLDEN_FILE, PII_ATTACK_FILE, REPORTS_DIR, SYNTHETIC_FILE  # noqa: E402
from app.core.schema import DecisionLog  # noqa: E402

D = list(framework.DOMAINS)
TARGET_SEL, TARGET_COV, TARGET_ECE = 0.85, 0.65, 0.10


def jl(p):
    with open(p, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def strip(r):
    return {k: r[k] for k in DecisionLog.model_fields}


def evaluate_set(name: str, rows: list[dict], engine) -> dict:
    t0 = time.time()
    out = engine.classify_records([strip(r) for r in rows])
    elapsed = time.time() - t0
    res = {r.log_id: r for r in out.results}
    lab = [r for r in rows if r["gold_domain"]]

    def ok(pred, r):
        return pred == r["gold_domain"] or pred in r["gold_alt_domains"]

    y_true, y_all, y_cls_true, y_cls = [], [], [], []
    conf_cal, conf_raw, conf_lrcal, corr, corr_raw, corr_lrcal = [], [], [], [], [], []
    n_classified = n_correct_cls = 0
    failures = []
    for r in lab:
        c = res[r["log_id"]]
        top = max(D, key=lambda d: c.domain_probs[d])
        pred_obj = engine.model.predict(strip(r) | {"log_id": r["log_id"]}, alpha=engine.thr.alpha)
        raw_top = max(D, key=lambda d: pred_obj.p_lr_raw[d])
        cal_top = max(D, key=lambda d: pred_obj.p_lr[d])
        truth = top if ok(top, r) else r["gold_domain"]
        y_true.append(truth); y_all.append(top)
        conf_cal.append(c.confidence); corr.append(ok(top, r))
        conf_raw.append(max(pred_obj.p_lr_raw.values())); corr_raw.append(ok(raw_top, r))
        conf_lrcal.append(max(pred_obj.p_lr.values())); corr_lrcal.append(ok(cal_top, r))
        if c.status == "classified":
            n_classified += 1
            n_correct_cls += ok(c.primary_domain, r)
            y_cls_true.append(c.primary_domain if ok(c.primary_domain, r) else r["gold_domain"]); y_cls.append(c.primary_domain)
            if not ok(c.primary_domain, r):
                failures.append({"log_id": r["log_id"], "gold": r["gold_competence"], "alt": r["gold_alt_domains"],
                                 "pred": c.primary_domain, "competence": c.competence_id, "confidence": round(c.confidence, 3),
                                 "lang": r["lang"]})
    conf_cal, corr = np.array(conf_cal), np.array(corr, dtype=float)
    cm = [[int(sum(1 for t, p in zip(y_true, y_all) if t == a and p == b)) for b in D] for a in D]
    ece_after, rel_bins = ece(conf_cal, corr)
    ece_before, rel_before = ece(np.array(conf_raw), np.array(corr_raw, dtype=float))
    ece_lrcal, _ = ece(np.array(conf_lrcal), np.array(corr_lrcal, dtype=float))
    rc = risk_coverage(conf_cal, corr)
    at_target = [p for p in rc if p["coverage"] >= TARGET_COV]
    sel_at_cov = at_target[0]["selective_accuracy"] if at_target else None

    # abstention quality (over all rows incl. edge cases)
    abst = [r for r in rows if res[r["log_id"]].status == "abstained"]
    abst_good = [r for r in abst if r["should_abstain"] or r["edge_case"] == "ambiguous"]
    should = [r for r in rows if r["should_abstain"]]
    should_handled = [r for r in should if res[r["log_id"]].status == "abstained" or res[r["log_id"]].flags]
    # blind acceptance
    ba_pred = {r["log_id"] for r in rows if "BLIND_ACCEPTANCE" in res[r["log_id"]].flags}
    ba_true = {r["log_id"] for r in rows if "BLIND_ACCEPTANCE" in r["should_flag"]}
    # ambiguous (two acceptable domains): sorted into one of them, or left to the teacher; and is it named as such?
    amb_rows = [r for r in rows if r["edge_case"] == "ambiguous"]
    amb_sorted_ok = sum(1 for r in amb_rows if res[r["log_id"]].status == "classified" and ok(res[r["log_id"]].primary_domain, r))
    amb_left = sum(1 for r in amb_rows if res[r["log_id"]].status == "abstained")
    amb_pred = {r["log_id"] for r in rows if "AMBIGUOUS_MULTI_DOMAIN" in res[r["log_id"]].flags}
    amb_true = {r["log_id"] for r in amb_rows}
    # grounding
    g_ok = 0
    for r in rows:
        c = res[r["log_id"]]
        rep = grounding.validate_evidence(strip(r), c.rationale.evidence, c.competence_id)
        rt = grounding.validate_rationale_text(c.rationale.text_en + " " + c.rationale.text_de, c.rationale.evidence)
        has_ev = c.status != "classified" or len(c.rationale.evidence) >= 1
        has_reason = c.status != "abstained" or len(c.abstain_reasons) >= 1
        g_ok += rep.ok and rt.ok and has_ev and has_reason
    n_lab = len(lab)
    # rules-only baseline (lexicon alone, no statistical model) - shows what the LR adds
    from app.core import lexicon
    rules_ok = 0
    for r in lab:
        hits = lexicon.match(r["reason"])
        if hits:
            rp = lexicon.rule_probs(hits)
            rules_ok += ok(max(sorted(rp), key=lambda d: rp[d]), r)
    rules_no_hit = sum(1 for r in lab if not lexicon.match(r["reason"]))
    # 95% bootstrap intervals (seeded) — the golden set is small, so point estimates are noisy
    rng = np.random.default_rng(2027)
    cls_mask = np.array([res[r["log_id"]].status == "classified" for r in lab])
    boots_acc, boots_ece, boots_sel, boots_cov = [], [], [], []
    for _ in range(1000):
        idx = rng.integers(0, n_lab, n_lab)
        boots_acc.append(corr[idx].mean())
        boots_ece.append(ece(conf_cal[idx], corr[idx])[0])
        cm_ = cls_mask[idx]
        boots_cov.append(cm_.mean())
        if cm_.any():
            boots_sel.append(corr[idx][cm_].mean())
    ci = lambda xs: [round(float(np.percentile(xs, 2.5)), 4), round(float(np.percentile(xs, 97.5)), 4)]  # noqa: E731
    return {
        "bootstrap_95ci": {"accuracy_all": ci(boots_acc), "ece_final_ensemble": ci(boots_ece),
                           "selective_accuracy": ci(boots_sel), "coverage": ci(boots_cov), "n_resamples": 1000},
        "set": name, "n_logs": len(rows), "n_domain_labelled": n_lab,
        "n_classified": n_classified, "n_abstained": len(abst),
        "accuracy_all": round(float(corr.mean()), 4),
        "rules_only_accuracy": round(rules_ok / n_lab, 4) if n_lab else None,
        "rules_only_no_cue_hit": rules_no_hit,
        "macro_f1_all": round(float(f1_score(y_true, y_all, labels=D, average="macro", zero_division=0)), 4),
        "macro_f1_non_abstained": round(float(f1_score(y_cls_true, y_cls, labels=D, average="macro", zero_division=0)), 4) if y_cls else None,
        "selective_accuracy": round(n_correct_cls / n_classified, 4) if n_classified else None,
        "coverage": round(n_classified / n_lab, 4) if n_lab else None,
        "selective_accuracy_at_coverage_0_65": sel_at_cov,
        "ece_before_calibration_raw_lr": ece_before, "ece_calibrated_lr": ece_lrcal, "ece_final_ensemble": ece_after,
        "confusion_matrix": {"labels": D, "rows_true_cols_pred": cm},
        "reliability_bins": rel_bins, "reliability_bins_raw_lr": rel_before, "risk_coverage": rc,
        "abstention_precision": round(len(abst_good) / len(abst), 4) if abst else None,
        "should_abstain_handled_rate": round(len(should_handled) / len(should), 4) if should else None,
        "abstain_reasons": dict(Counter(a.value for r in abst for a in res[r["log_id"]].abstain_reasons)),
        "blind_acceptance_precision": round(len(ba_pred & ba_true) / len(ba_pred), 4) if ba_pred else None,
        "blind_acceptance_recall": round(len(ba_pred & ba_true) / len(ba_true), 4) if ba_true else None,
        "n_ambiguous": len(amb_rows),
        "ambiguous_sorted_acceptable": amb_sorted_ok,
        "ambiguous_left_to_teacher": amb_left,
        "ambiguous_flag_precision": round(len(amb_pred & amb_true) / len(amb_pred), 4) if amb_pred else None,
        "ambiguous_flag_recall": round(len(amb_pred & amb_true) / len(amb_true), 4) if amb_true else None,
        "grounding_pass_rate": round(g_ok / len(rows), 4),
        "classify_seconds": round(elapsed, 3),
        "failures": failures,
    }


def main() -> None:
    engine = pipeline.load_engine()  # offline: no paraphraser
    golden = jl(GOLDEN_FILE)
    synth = jl(SYNTHETIC_FILE)
    m_gold = evaluate_set("golden", golden, engine)
    m_syn = evaluate_set("synthetic_in_sample", synth, engine)

    fx = jl(PII_ATTACK_FILE)
    out = engine.classify_records([x["log"] for x in fx])
    by_id = {r.log_id: r for r in out.results}
    att = [x for x in fx if x["expect_pii"]]
    look = [x for x in fx if not x["expect_pii"]]
    pii_recall = sum(by_id[x["log"]["log_id"]].status == "rejected_pii" for x in att) / len(att)
    pii_fp = sum(by_id[x["log"]["log_id"]].status == "rejected_pii" for x in look) / len(look)

    fb = rationale.fallback_stats()
    n_llm = sum(fb.values())
    metrics = {
        "model_version": engine.model_version, "data_hash": engine.data_hash, "thresholds_version": engine.thr.version,
        "thresholds": {"tau": engine.thr.tau, "delta": engine.thr.delta, "alpha": engine.thr.alpha,
                       "min_reason_tokens": engine.thr.min_reason_tokens, "k_min_group": engine.thr.k_min_group},
        "targets": {"selective_accuracy": TARGET_SEL, "coverage": TARGET_COV, "ece": TARGET_ECE},
        "golden": m_gold, "synthetic_in_sample": m_syn,
        "pii": {"n_attacks": len(att), "n_lookalikes": len(look), "recall": round(pii_recall, 4), "false_positive_rate": round(pii_fp, 4)},
        "llm": {"provider_active": engine.paraphraser is not None,
                "fallback_rate": round(fb.get("template_fallback", 0) / n_llm, 4) if n_llm else None},
        "targets_met": {
            "selective_accuracy_at_configured_thresholds": bool(m_gold["selective_accuracy"] and m_gold["selective_accuracy"] >= TARGET_SEL),
            "coverage_at_configured_thresholds": bool(m_gold["coverage"] and m_gold["coverage"] >= TARGET_COV),
            "ece_final_ensemble": m_gold["ece_final_ensemble"] <= TARGET_ECE,
            "pii_recall_100": pii_recall == 1.0, "grounding_100": m_gold["grounding_pass_rate"] == 1.0,
        },
    }
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (REPORTS_DIR / "summary.md").write_text(summary_md(metrics), encoding="utf-8", newline="\n")
    print(summary_md(metrics))


def pct(x):
    return "n/a" if x is None else f"{x * 100:.1f}%"


def summary_md(m: dict) -> str:
    g, s = m["golden"], m["synthetic_in_sample"]
    tm = m["targets_met"]
    yes = lambda b: "met" if b else "**missed**"  # noqa: E731
    lines = [
        "# Evaluation summary (generated by scripts/evaluate.py — do not edit by hand)", "",
        f"Model `{m['model_version']}` · data hash `{m['data_hash']}` · thresholds `{m['thresholds_version']}` "
        f"(tau={m['thresholds']['tau']}, delta={m['thresholds']['delta']}, alpha={m['thresholds']['alpha']})", "",
        "**Headline = hand-written golden set** (held out, different style; never used for training or tuning). "
        "Synthetic in-sample numbers are shown only to make the synthetic-to-real gap visible — they are inflated.", "",
        "| metric | golden (headline) | synthetic in-sample (inflated) | target |", "|---|---|---|---|",
        f"| logs (domain-labelled) | {g['n_logs']} ({g['n_domain_labelled']}) | {s['n_logs']} ({s['n_domain_labelled']}) | |",
        f"| selective accuracy @ configured thresholds | {pct(g['selective_accuracy'])} | {pct(s['selective_accuracy'])} | ≥ {pct(m['targets']['selective_accuracy'])} — {yes(tm['selective_accuracy_at_configured_thresholds'])} |",
        f"| coverage @ configured thresholds | {pct(g['coverage'])} | {pct(s['coverage'])} | ≥ {pct(m['targets']['coverage'])} — {yes(tm['coverage_at_configured_thresholds'])} |",
        f"| selective accuracy @ 65% coverage (risk-coverage curve) | {pct(g['selective_accuracy_at_coverage_0_65'])} | {pct(s['selective_accuracy_at_coverage_0_65'])} | |",
        f"| accuracy, no abstention | {pct(g['accuracy_all'])} | {pct(s['accuracy_all'])} | |",
        f"| macro-F1 (all) | {g['macro_f1_all']} | {s['macro_f1_all']} | |",
        f"| macro-F1 (non-abstained) | {g['macro_f1_non_abstained']} | {s['macro_f1_non_abstained']} | |",
        f"| ECE raw LR (before calibration) | {g['ece_before_calibration_raw_lr']} | {s['ece_before_calibration_raw_lr']} | |",
        f"| ECE calibrated LR | {g['ece_calibrated_lr']} | {s['ece_calibrated_lr']} | |",
        f"| ECE final ensemble | {g['ece_final_ensemble']} | {s['ece_final_ensemble']} | ≤ {m['targets']['ece']} — {yes(tm['ece_final_ensemble'])} |",
        f"| abstention precision | {pct(g['abstention_precision'])} | {pct(s['abstention_precision'])} | |",
        f"| should-abstain items abstained or flagged | {pct(g['should_abstain_handled_rate'])} | {pct(s['should_abstain_handled_rate'])} | 100% |",
        f"| blind-acceptance precision / recall | {pct(g['blind_acceptance_precision'])} / {pct(g['blind_acceptance_recall'])} | {pct(s['blind_acceptance_precision'])} / {pct(s['blind_acceptance_recall'])} | |",
        f"| ambiguous logs: sorted to an acceptable domain / left to teacher | {g['ambiguous_sorted_acceptable']} / {g['ambiguous_left_to_teacher']} of {g['n_ambiguous']} | {s['ambiguous_sorted_acceptable']} / {s['ambiguous_left_to_teacher']} of {s['n_ambiguous']} | |",
        f"| \"fits two domains\" flag precision / recall | {pct(g['ambiguous_flag_precision'])} / {pct(g['ambiguous_flag_recall'])} | {pct(s['ambiguous_flag_precision'])} / {pct(s['ambiguous_flag_recall'])} | |",
        f"| grounding pass rate | {pct(g['grounding_pass_rate'])} | {pct(s['grounding_pass_rate'])} | 100% — {yes(tm['grounding_100'])} |",
        f"| classification time | {g['classify_seconds']} s | {s['classify_seconds']} s | ≤ 2 s for 160 logs |",
        f"| PII recall / false-positive rate ({m['pii']['n_attacks']} attacks, {m['pii']['n_lookalikes']} look-alikes) | {pct(m['pii']['recall'])} / {pct(m['pii']['false_positive_rate'])} | | 100% / 0% |",
        f"| LLM paraphrase fallback rate | {'offline (no LLM)' if not m['llm']['provider_active'] else pct(m['llm']['fallback_rate'])} | | |",
        "", f"Golden 95% bootstrap intervals (1000 resamples): selective accuracy {g['bootstrap_95ci']['selective_accuracy']}, "
            f"coverage {g['bootstrap_95ci']['coverage']}, ECE {g['bootstrap_95ci']['ece_final_ensemble']}.", "",
        f"Golden abstain reasons: {g['abstain_reasons']}", "",
        "Golden confusion matrix (rows = gold, cols = argmax prediction; alt-domain hits count as correct):", "",
        "| | " + " | ".join(g["confusion_matrix"]["labels"]) + " |", "|---" * 5 + "|",
        *[f"| {lab} | " + " | ".join(str(v) for v in row) + " |" for lab, row in zip(g["confusion_matrix"]["labels"], g["confusion_matrix"]["rows_true_cols_pred"])],
        "", f"Golden misclassifications among classified items: {len(g['failures'])}",
        *[f"- gold {f['gold']} (alt {f['alt']}) → predicted {f['pred']}/{f['competence']} at {f['confidence']} ({f['lang']})" for f in g["failures"]],
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
