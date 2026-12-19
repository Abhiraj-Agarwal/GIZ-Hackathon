"""Train the domain classifier and tune alpha / tau / delta on a DEV split of the synthetic data.

- Dev split is grouped by template_id (whole templates are held out), so dev measures generalisation
  to unseen phrasing instead of memorised templates.
- The golden set is NOT touched here.
- Tuned values are written back into config/thresholds.yaml (comments preserved) and the final
  model is refit on all synthetic data.

    python scripts/train.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.model_selection import GroupShuffleSplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import abstention, framework  # noqa: E402
from app.core.calibration_metrics import ece  # noqa: E402
from app.core.classifier import CompetenceModel  # noqa: E402
from app.core.config import load_thresholds  # noqa: E402
from app.core.paths import MODEL_CARD_FILE, MODEL_FILE, MODELS_DIR, SYNTHETIC_FILE, THRESHOLDS_FILE  # noqa: E402
from app.core.schema import DecisionLog  # noqa: E402

SEED = 2027
ALPHAS = [0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0]
TAUS = [round(x, 2) for x in np.arange(0.35, 0.81, 0.05)]
DELTAS = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
SELECTIVE_TARGET = 0.90  # dev target; golden target is 0.85 at coverage >= 0.65
# Prior (spec starting values). Synthetic dev has no synthetic-to-real gap, so dev evidence may only
# make thresholds STRICTER than these priors, never looser (DECISIONS.md D2.2).
TAU_FLOOR, DELTA_FLOOR = 0.55, 0.15


def load_rows() -> list[dict]:
    with open(SYNTHETIC_FILE, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def as_log(r: dict) -> dict:
    return DecisionLog.model_validate({k: r[k] for k in DecisionLog.model_fields}).model_dump(mode="json")


def correct(top: str, r: dict) -> bool:
    return top == r["gold_domain"] or top in (r.get("gold_alt_domains") or [])


def selective(preds: list[tuple[dict, object]], thr) -> tuple[float, float]:
    """(selective accuracy, coverage) over domain-labelled rows."""
    n = cls = ok = 0
    for r, pred in preds:
        if not r["gold_domain"]:
            continue
        n += 1
        d = abstention.decide(as_log(r), pred.p, pred.p_lr, pred.p_rules, pred.hits, thr)
        if not d.abstain:
            cls += 1
            ok += correct(d.top, r)
    return (ok / cls if cls else 0.0), (cls / n if n else 0.0)


def update_yaml(values: dict[str, float]) -> None:
    text = THRESHOLDS_FILE.read_text(encoding="utf-8")
    for k, v in values.items():
        text, n = re.subn(rf"^({k}:\s*)([0-9.]+)", rf"\g<1>{v}", text, flags=re.M)
        if n != 1:
            raise SystemExit(f"could not update {k} in thresholds.yaml")
    THRESHOLDS_FILE.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    t0 = time.time()
    rows = load_rows()
    data_bytes = SYNTHETIC_FILE.read_bytes()
    data_hash = hashlib.sha256(data_bytes).hexdigest()[:12]
    lab = [r for r in rows if r["gold_domain"]]
    groups = [r["template_id"] for r in lab]

    gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=SEED)
    tr_idx, dev_idx = next(gss.split(lab, groups=groups))
    train, dev = [lab[i] for i in tr_idx], [lab[i] for i in dev_idx]
    dev_templates = {r["template_id"] for r in dev}
    dev_edges = [r for r in rows if not r["gold_domain"]][::2]  # half of the edge cases join dev for abstention checks

    # -------- calibration folds x alpha, chosen on DEV (ECE of the final ensemble, then log loss)
    train_rows = [as_log(r) for r in train]
    variants = {}
    for name, grp in (("grouped", [r["template_id"] for r in train]), ("random", None)):
        m = CompetenceModel(alpha=0.6, calibration="auto").fit(
            train_rows, [r["gold_domain"] for r in train], [r["gold_competence"] for r in train], groups=grp)
        rows_a = []
        for a in ALPHAS:
            preds = m.predict_many([as_log(r) for r in dev], alpha=a)
            corr = np.array([correct(max(p.p, key=p.p.get), r) for r, p in zip(dev, preds)], dtype=float)
            conf = np.array([max(p.p.values()) for p in preds])
            ll = -np.mean([np.log(max(p.p[r["gold_domain"]], 1e-9)) for r, p in zip(dev, preds)])
            rows_a.append({"alpha": a, "dev_accuracy": round(float(corr.mean()), 4), "dev_log_loss": round(float(ll), 4),
                           "dev_ece": ece(conf, corr)[0]})
        best = sorted(rows_a, key=lambda x: (x["dev_log_loss"], -x["dev_accuracy"]))[0]
        variants[name] = {"model": m, "alpha_search": rows_a, "best": best}
    chosen_variant = min(variants, key=lambda k: (variants[k]["best"]["dev_ece"], k != "grouped"))
    model = variants[chosen_variant]["model"]
    alpha_rows = variants[chosen_variant]["alpha_search"]
    best_alpha = variants[chosen_variant]["best"]["alpha"]

    # -------- tau / delta
    preds = [(r, model.predict(as_log(r), alpha=best_alpha)) for r in dev + dev_edges]
    grid = []
    for tau in TAUS:
        for delta in DELTAS:
            thr = load_thresholds(tau=float(tau), delta=float(delta), alpha=best_alpha)
            sa, cov = selective(preds, thr)
            grid.append({"tau": float(tau), "delta": float(delta), "dev_selective_accuracy": round(sa, 4),
                         "dev_coverage": round(cov, 4)})
    ok = [g for g in grid if g["dev_selective_accuracy"] >= SELECTIVE_TARGET]
    if ok:
        chosen = sorted(ok, key=lambda g: (-g["dev_coverage"], -g["tau"], -g["delta"]))[0]
        rule = f"max dev coverage s.t. dev selective accuracy >= {SELECTIVE_TARGET}"
    else:
        chosen = sorted(grid, key=lambda g: (-g["dev_selective_accuracy"], -g["dev_coverage"]))[0]
        rule = "target unreachable on dev -> max dev selective accuracy"
    # never go below the configured safety floors
    chosen_tau = max(chosen["tau"], TAU_FLOOR)
    chosen_delta = max(chosen["delta"], DELTA_FLOOR)
    update_yaml({"tau": chosen_tau, "delta": chosen_delta, "alpha": best_alpha})

    # -------- final fit on all synthetic
    final = CompetenceModel(alpha=best_alpha, calibration="auto").fit(
        [as_log(r) for r in lab], [r["gold_domain"] for r in lab], [r["gold_competence"] for r in lab],
        groups=[r["template_id"] for r in lab] if chosen_variant == "grouped" else None)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, MODEL_FILE, compress=3)
    thr = load_thresholds()
    card = {
        "model_version": f"ailit-lrcal-{date.today().isoformat()}-{data_hash[:8]}",
        "data_hash": data_hash,
        "data_file": SYNTHETIC_FILE.name,
        "n_train": len(lab),
        "n_logs_total": len(rows),
        "sklearn_version": sklearn.__version__,
        "python": sys.version.split()[0],
        "calibration": final.calibration_used_,
        "calibration_folds": final.calibration_folds_,
        "calibration_variant_search": {k: v["best"] for k, v in variants.items()},
        "C": final.C,
        "alpha": best_alpha,
        "thresholds_version": thr.version,
        "tuned": {"tau": chosen_tau, "delta": chosen_delta, "alpha": best_alpha, "rule": rule,
                  "grid_choice": chosen, "tau_floor": TAU_FLOOR, "delta_floor": DELTA_FLOOR,
                  "alpha_rule": "min dev log loss (accuracy saturated)"},
        "dev_split": {"grouped_by": "template_id", "n_train": len(train), "n_dev": len(dev),
                      "n_dev_edge_cases": len(dev_edges), "n_dev_templates": len(dev_templates)},
        "alpha_search": alpha_rows,
        "framework": framework.meta(),
        "golden_used_for_training": False,
    }
    MODEL_CARD_FILE.write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (MODELS_DIR / "tuning_grid.json").write_text(json.dumps(grid, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: card[k] for k in ("model_version", "n_train", "calibration", "calibration_folds",
                                           "calibration_variant_search", "alpha", "tuned", "dev_split")}, indent=2))
    print(f"alpha search: {alpha_rows}")
    print(f"trained in {time.time() - t0:.1f}s -> {MODEL_FILE}")


if __name__ == "__main__":
    main()
