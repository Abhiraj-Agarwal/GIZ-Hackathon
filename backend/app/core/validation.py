"""Teacher-validation protocol: sample a queue (50 % uncertain + 50 % random), collect teacher labels
under EPHEMERAL item ids, and compute agreement + Cohen's kappa (own implementation)."""
from __future__ import annotations

import random
import threading
import uuid
from collections import Counter
from datetime import date
from typing import Iterable, Optional, Sequence

from sqlalchemy import select

from . import db
from .schema import ClassificationResult

LABELS = ("ENG", "CRE", "MAN", "SHA", "unclear")
KAPPA_OK = 0.6

# item_id -> display payload + model label (in memory only; lost on restart by design)
_queue: dict[str, dict] = {}
_qlock = threading.Lock()


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Cohen's kappa for two raters over the same items."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equally long, non-empty label sequences")
    n = len(a)
    cats = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[c] / n) * (cb[c] / n) for c in cats)
    if pe == 1.0:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1 - pe)


def model_label(r: ClassificationResult) -> str:
    return r.primary_domain if r.status == "classified" and r.primary_domain else "unclear"


def _uncertain(r: ClassificationResult, band_high: float) -> bool:
    return r.status == "abstained" or r.confidence < band_high


def sample(pairs: Iterable[tuple[dict, ClassificationResult]], class_code: str, n: int = 10, band_high: float = 0.75,
           seed: Optional[int] = None) -> list[dict]:
    rng = random.Random(seed)
    sel = [(lg, r) for lg, r in pairs if lg["class_code"] == class_code and r.status != "rejected_pii"]
    unc = [p for p in sel if _uncertain(p[1], band_high)]
    rest = [p for p in sel if not _uncertain(p[1], band_high)]
    k_unc = min(len(unc), n // 2)
    chosen = rng.sample(unc, k_unc)
    chosen += rng.sample(rest, min(len(rest), n - k_unc))
    if len(chosen) < n:  # top up from whatever is left
        left = [p for p in sel if p not in chosen]
        chosen += rng.sample(left, min(len(left), n - len(chosen)))
    rng.shuffle(chosen)
    items = []
    with _qlock:
        for lg, r in chosen:
            item_id = str(uuid.uuid4())
            _queue[item_id] = {"class_code": class_code, "model_label": model_label(r),
                               "was_uncertain": _uncertain(r, band_high)}
            items.append({"item_id": item_id, "reason": lg["reason"], "decision": lg["decision"],
                          "ai_tool_type": lg["ai_tool_type"], "task_type": lg["task_type"]})
    return items


def submit(item_id: str, label: Optional[str] = None, agree: Optional[bool] = None) -> dict:
    with _qlock:
        item = _queue.pop(item_id, None)
    if item is None:
        raise KeyError(item_id)
    if label is None:
        if agree is None:
            raise ValueError("provide a label or agree=true/false")
        label = item["model_label"] if agree else "disagree"
    if label not in LABELS and label != "disagree":
        raise ValueError(f"label must be one of {LABELS}")
    iso = date.today().isocalendar()
    with db.session() as s, s.begin():
        s.add(db.ValidationLabel(item_id=item_id, class_code=item["class_code"], model_label=item["model_label"],
                                 teacher_label=label, was_uncertain=item["was_uncertain"],
                                 labelled_week=f"{iso[0]}-W{iso[1]:02d}"))
    return {"item_id": item_id, "stored": True, "agrees_with_model": label == item["model_label"]}


def agreement(class_code: str, tau: float) -> dict:
    with db.session() as s:
        rows = s.scalars(select(db.ValidationLabel).where(db.ValidationLabel.class_code == class_code)).all()
    n = len(rows)
    out: dict = {"class_code": class_code, "n_labelled": n, "raw_agreement": None, "kappa": None,
                 "overrides": sum(r.teacher_label != r.model_label for r in rows),
                 "kappa_threshold": KAPPA_OK}
    if n == 0:
        out["recommendation"] = {"de": "Noch keine Bewertungen. Beschriften Sie mindestens 10 Einträge.",
                                 "en": "No labels yet. Label at least 10 items."}
        out["status"] = "insufficient"
        return out
    a = [r.model_label for r in rows]
    b = [r.teacher_label for r in rows]
    out["raw_agreement"] = round(sum(x == y for x, y in zip(a, b)) / n, 4)
    out["kappa"] = round(cohen_kappa(a, b), 4)
    new_tau = round(min(tau + 0.05, 0.9), 2)
    if n < 5:
        out["status"] = "insufficient"
        out["recommendation"] = {"de": f"Erst {n} Bewertungen – für eine belastbare Aussage mindestens 10 beschriften.",
                                 "en": f"Only {n} labels so far—label at least 10 for a reliable estimate."}
    elif out["kappa"] < KAPPA_OK:
        out["status"] = "below_threshold"
        out["recommendation"] = {
            "de": f"κ < {KAPPA_OK}: Schwelle tau von {tau} auf {new_tau} anheben, Hinweiswort-Lexikon prüfen und neu trainieren. Ihr Urteil hat Vorrang.",
            "en": f"κ < {KAPPA_OK}: raise tau from {tau} to {new_tau}, review the cue lexicon and retrain. Your judgement overrides the system."}
    else:
        out["status"] = "ok"
        out["recommendation"] = {"de": f"Übereinstimmung ausreichend (κ ≥ {KAPPA_OK}). Wöchentlich 10 Einträge weiter prüfen.",
                                 "en": f"Agreement acceptable (κ ≥ {KAPPA_OK}). Keep reviewing 10 items weekly."}
    return out


def queue_size() -> int:
    return len(_queue)
