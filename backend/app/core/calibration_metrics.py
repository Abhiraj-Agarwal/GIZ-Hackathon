"""Calibration and selective-prediction metrics shared by train.py and evaluate.py."""
from __future__ import annotations

import numpy as np


def ece(conf: np.ndarray, correct: np.ndarray, bins: int = 10) -> tuple[float, list[dict]]:
    edges = np.linspace(0, 1, bins + 1)
    total, out = 0.0, []
    for i in range(bins):
        lo, hi = edges[i], edges[i + 1]
        m = (conf > lo) & (conf <= hi) if i else (conf >= lo) & (conf <= hi)
        if m.sum() == 0:
            out.append({"bin": i, "lo": round(lo, 2), "hi": round(hi, 2), "n": 0, "confidence": None, "accuracy": None})
            continue
        c, a = float(conf[m].mean()), float(correct[m].mean())
        total += m.sum() / len(conf) * abs(c - a)
        out.append({"bin": i, "lo": round(lo, 2), "hi": round(hi, 2), "n": int(m.sum()), "confidence": round(c, 4), "accuracy": round(a, 4)})
    return round(float(total), 4), out


def risk_coverage(conf: np.ndarray, correct: np.ndarray) -> list[dict]:
    order = np.argsort(-conf, kind="stable")
    pts = []
    for k in range(1, len(order) + 1):
        sel = correct[order[:k]]
        pts.append({"coverage": round(k / len(order), 4), "selective_accuracy": round(float(sel.mean()), 4),
                    "risk": round(1 - float(sel.mean()), 4), "threshold": round(float(conf[order[k - 1]]), 4)})
    return pts
