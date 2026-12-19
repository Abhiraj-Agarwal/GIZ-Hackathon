"""Figures for the report/UI from reports/metrics/metrics.json (no recomputation, no invented numbers).

    python scripts/make_figures.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.paths import FIGURES_DIR, REPORTS_DIR  # noqa: E402

INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, ORANGE = "#2563eb", "#d97706"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})


def reliability(m: dict, out: Path) -> None:
    g = m["golden"]
    fig, ax = plt.subplots(figsize=(4.2, 3.6), dpi=200)
    ax.plot([0, 1], [0, 1], ls="--", color=MUTED, lw=1, label="perfect calibration")
    for key, color, lab in (("reliability_bins_raw_lr", ORANGE, f"raw LR (ECE {g['ece_before_calibration_raw_lr']})"),
                            ("reliability_bins", BLUE, f"final ensemble (ECE {g['ece_final_ensemble']})")):
        pts = [(b["confidence"], b["accuracy"], b["n"]) for b in g[key] if b["n"]]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", color=color, lw=1.8, label=lab,
                markersize=4)
    ax.set(xlim=(0, 1), ylim=(0, 1.05), xlabel="predicted confidence", ylabel="observed accuracy")
    ax.set_title(f"Reliability — golden set (n={g['n_domain_labelled']})", color=INK, fontsize=10, loc="left")
    ax.grid(color=GRID, lw=0.6)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def risk_coverage(m: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(4.2, 3.6), dpi=200)
    for key, color, lab in (("golden", BLUE, "golden (held out)"), ("synthetic_in_sample", MUTED, "synthetic in-sample")):
        rc = m[key]["risk_coverage"]
        ax.plot([p["coverage"] for p in rc], [p["selective_accuracy"] for p in rc], color=color, lw=1.8, label=lab)
    g = m["golden"]
    ax.scatter([g["coverage"]], [g["selective_accuracy"]], color=BLUE, zorder=5, s=28)
    ax.annotate(f"configured τ={m['thresholds']['tau']}, δ={m['thresholds']['delta']}\n"
                f"{g['selective_accuracy']:.0%} acc @ {g['coverage']:.0%} cov",
                (g["coverage"], g["selective_accuracy"]), xytext=(-110, -42), textcoords="offset points", fontsize=7.5,
                color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    ax.axhline(m["targets"]["selective_accuracy"], color=ORANGE, lw=0.8, ls=":")
    ax.axvline(m["targets"]["coverage"], color=ORANGE, lw=0.8, ls=":")
    ax.set(xlim=(0, 1.02), ylim=(0.5, 1.02), xlabel="coverage (share classified)", ylabel="selective accuracy")
    ax.set_title("Risk–coverage", color=INK, fontsize=10, loc="left")
    ax.grid(color=GRID, lw=0.6)
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def confusion(m: dict, out: Path) -> None:
    cm = m["golden"]["confusion_matrix"]
    fig, ax = plt.subplots(figsize=(3.8, 3.4), dpi=200)
    data = cm["rows_true_cols_pred"]
    ax.imshow(data, cmap="Blues")
    labs = cm["labels"]
    ax.set_xticks(range(4), labs); ax.set_yticks(range(4), labs)
    mx = max(max(r) for r in data)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, data[i][j], ha="center", va="center", color="white" if data[i][j] > mx / 2 else INK, fontsize=10)
    ax.set(xlabel="predicted (argmax)", ylabel="gold")
    ax.set_title("Confusion — golden", color=INK, fontsize=10, loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def main() -> None:
    m = json.loads((REPORTS_DIR / "metrics.json").read_text(encoding="utf-8"))
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    reliability(m, FIGURES_DIR / "reliability_diagram.png")
    risk_coverage(m, FIGURES_DIR / "risk_coverage.png")
    confusion(m, FIGURES_DIR / "confusion_matrix.png")
    print(f"figures -> {FIGURES_DIR}")


if __name__ == "__main__":
    main()
