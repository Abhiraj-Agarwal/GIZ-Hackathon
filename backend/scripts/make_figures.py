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

# Same look as the dashboard: dark-grey data, light-grey context, one teal accent for the line that matters.
INK, MUTED, GRID = "#141414", "#4b5260", "#e5e7eb"
ACCENT, LIGHT = "#0f5257", "#a9aeb7"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})


def reliability(m: dict, out: Path) -> None:
    g = m["golden"]
    fig, ax = plt.subplots(figsize=(4.2, 3.6), dpi=200)
    ax.plot([0, 1], [0, 1], ls="--", color=MUTED, lw=1, label="perfect calibration")
    # One line: the final system. The raw-LR comparison stays in the report table, not on the chart.
    pts = [(b["confidence"], b["accuracy"]) for b in g["reliability_bins"] if b["n"]]
    ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", color=ACCENT, lw=2, markersize=5,
            label=f"final system (ECE {g['ece_final_ensemble']:.3f})")
    ax.set(xlim=(0, 1), ylim=(0, 1.05), xlabel="predicted confidence", ylabel="observed accuracy")
    ax.set_title(f"Does confidence match accuracy? (n={g['n_domain_labelled']})", color=INK, fontsize=11, loc="left")
    ax.grid(color=GRID, lw=0.6)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def risk_coverage(m: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(4.2, 3.6), dpi=200)
    # One line: the held-out golden set. The inflated synthetic curve stays out of the picture.
    g = m["golden"]
    rc = g["risk_coverage"]
    ax.plot([p["coverage"] for p in rc], [p["selective_accuracy"] for p in rc], color=ACCENT, lw=2, label="golden set (held out)")
    ax.scatter([g["coverage"]], [g["selective_accuracy"]], color=ACCENT, zorder=5, s=40)
    ax.annotate(f"today (τ={m['thresholds']['tau']}, δ={m['thresholds']['delta']}):\n"
                f"{g['selective_accuracy']:.0%} right, {g['coverage']:.0%} decided",
                (g["coverage"], g["selective_accuracy"]), xytext=(-110, -42), textcoords="offset points", fontsize=9,
                color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    ax.axhline(m["targets"]["selective_accuracy"], color=MUTED, lw=0.8, ls=":", label="targets")
    ax.axvline(m["targets"]["coverage"], color=MUTED, lw=0.8, ls=":")
    ax.set(xlim=(0, 1.02), ylim=(0.5, 1.02), xlabel="coverage (share classified)", ylabel="selective accuracy")
    ax.set_title("Accuracy when it may abstain", color=INK, fontsize=11, loc="left")
    ax.grid(color=GRID, lw=0.6)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def confusion(m: dict, out: Path) -> None:
    cm = m["golden"]["confusion_matrix"]
    fig, ax = plt.subplots(figsize=(3.8, 3.4), dpi=200)
    data = cm["rows_true_cols_pred"]
    from matplotlib.colors import LinearSegmentedColormap
    ax.imshow(data, cmap=LinearSegmentedColormap.from_list("teal", ["#f5f6f8", ACCENT]))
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


def pipeline_diagram(out: Path) -> None:
    from matplotlib.patches import FancyBboxPatch
    steps = [("PII guard", "regex + name context\nreject & redact"), ("Schema", "extra=forbid\nno identity fields"),
             ("Cue lexicon", "135 DE/EN cues\nspans + offsets"), ("Calibrated LR", "TF-IDF + structure\nsigmoid calibration"),
             ("Ensemble", "α·LR + (1−α)·rules"), ("Abstain / flags", "τ, δ, evidence,\nscope, conflict"),
             ("Grounding", "spans = log text\nquotes ⊆ evidence"), ("Rationale + label", "DE/EN template\n(LLM only rephrases)"),
             ("k-anonymous\naggregates", "k = 5, complementary\nsuppression"), ("Next-lesson tips", "rule table\ncites metric + n")]
    fig, ax = plt.subplots(figsize=(10, 2.6), dpi=200)
    ax.set_xlim(0, 5); ax.set_ylim(0, 2); ax.axis("off")
    for i, (title, sub) in enumerate(steps):
        row, col = divmod(i, 5)
        x, y = col + 0.06, 1.08 - row * 1.02
        colr = ACCENT if i in (3, 5) else "#ffffff"
        fg = "#ffffff" if i in (3, 5) else INK
        ax.add_patch(FancyBboxPatch((x, y), 0.86, 0.8, boxstyle="round,pad=0.02,rounding_size=0.06", fc=colr, ec=INK, lw=1))
        ax.text(x + 0.43, y + 0.56, title, ha="center", va="center", fontsize=8.5, weight="bold", color=fg)
        ax.text(x + 0.43, y + 0.24, sub, ha="center", va="center", fontsize=6.6, color=fg if i in (3, 5) else MUTED)
        if col < 4:
            ax.annotate("", (x + 0.98, y + 0.4), (x + 0.88, y + 0.4), arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1})
    ax.annotate("", (0.49, 0.9), (4.49, 1.08), arrowprops={"arrowstyle": "-|>", "color": MUTED, "lw": 0.8,
                                                               "connectionstyle": "arc3,rad=0.0", "linestyle": "--"})
    fig.tight_layout(pad=0.2); fig.savefig(out); plt.close(fig)


def main() -> None:
    m = json.loads((REPORTS_DIR / "metrics.json").read_text(encoding="utf-8"))
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    reliability(m, FIGURES_DIR / "reliability_diagram.png")
    risk_coverage(m, FIGURES_DIR / "risk_coverage.png")
    confusion(m, FIGURES_DIR / "confusion_matrix.png")
    pipeline_diagram(FIGURES_DIR / "pipeline.png")
    print(f"figures -> {FIGURES_DIR}")


if __name__ == "__main__":
    main()
