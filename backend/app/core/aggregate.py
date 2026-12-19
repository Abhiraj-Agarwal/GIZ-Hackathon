"""Class-level aggregates with k-anonymity suppression on EVERY cell.

Count cells:  1 <= n < k  -> {"suppressed": true}; 0 is shown as 0 (reveals nothing about anyone).
Complementary suppression: if the cell's group total (denominator) is 1..k-1, EVERY cell of that group is
suppressed, zeros included - otherwise visible zeros would reveal where the hidden few logs are.
Rate cells:   denominator < k -> {"suppressed": true}.
Nothing here is ever keyed by a log, pupil or person; only by class code, ISO week and category.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Iterable, Optional

from . import framework, lexicon
from .features import tokens
from .schema import ClassificationResult

DOMAINS = list(framework.DOMAINS)
DECISIONS = ["accept", "change", "reject"]
VERIFS = ["checked_source", "compared_tools", "asked_teacher", "asked_peer", "tested_prompts", "none"]
CONF_LEVELS = {"low": (1, 2), "mid": (3, 3), "high": (4, 5)}
ABSTAIN_REASONS = ["LOW_CONFIDENCE", "LOW_MARGIN", "INSUFFICIENT_EVIDENCE", "CONFLICTING_SIGNALS", "OUT_OF_SCOPE"]
SUPPRESSED = {"suppressed": True}


def count_cell(n: int, k: int, denom: Optional[int] = None) -> dict:
    if 0 < n < k or (denom is not None and 0 < denom < k):
        return dict(SUPPRESSED)
    cell: dict[str, Any] = {"n": n}
    if denom is not None:
        cell["share"] = round(n / denom, 4) if denom >= k and denom > 0 else None
    return cell


def rate_cell(num: int, denom: int, k: int) -> dict:
    if denom < k:
        return dict(SUPPRESSED)
    return {"value": round(num / denom, 4) if denom else 0.0, "n": denom}


def is_suppressed(cell: dict) -> bool:
    return bool(cell.get("suppressed"))


def _inherit(parent: dict, children: Any) -> Any:
    """Nested cells inherit the parent's suppression (a hidden total must not be recoverable from its parts)."""
    if not is_suppressed(parent):
        return children
    if isinstance(children, dict):
        if "n" in children or "suppressed" in children:
            return dict(SUPPRESSED)
        return {k: _inherit(parent, v) for k, v in children.items()}
    if isinstance(children, list):  # strip keeps its 19 slots (ids only), theme lists disappear
        return [{"competence_id": c["competence_id"], "domain": c["domain"], **SUPPRESSED}
                for c in children if isinstance(c, dict) and "competence_id" in c]
    return children


Pair = tuple[dict, ClassificationResult]


def _filter(pairs: Iterable[Pair], class_code: str, week: Optional[str]) -> list[Pair]:
    return [(lg, r) for lg, r in pairs if lg["class_code"] == class_code and (week is None or lg["iso_week"] == week)]


def class_list(pairs: Iterable[Pair], k: int) -> list[dict]:
    c = Counter(lg["class_code"] for lg, _ in pairs)
    return [{"class_code": code, "logs": count_cell(n, k)} for code, n in sorted(c.items())]


def weeks_of(pairs: Iterable[Pair], class_code: str) -> list[str]:
    return sorted({lg["iso_week"] for lg, _ in pairs if lg["class_code"] == class_code})


def summary(pairs: Iterable[Pair], class_code: str, week: Optional[str], k: int, pii_rejections: int = 0,
            lang: str = "en") -> dict:
    sel = _filter(pairs, class_code, week)
    n = len(sel)
    classified = [(lg, r) for lg, r in sel if r.status == "classified"]
    abstained = [(lg, r) for lg, r in sel if r.status == "abstained"]
    nc = len(classified)
    by_dom = Counter(r.primary_domain for _, r in classified)

    domains = {}
    for d in DOMAINS:
        d_items = [(lg, r) for lg, r in classified if r.primary_domain == d]
        dec = Counter(lg["decision"] for lg, _ in d_items)
        themes = Counter(lexicon.theme_key(e.cue_id) for _, r in d_items for e in r.rationale.evidence
                         if e.cue_id and lexicon.cues_by_id()[e.cue_id].domain == d)
        comp = Counter(r.competence_id for _, r in d_items)
        dcount = count_cell(by_dom.get(d, 0), k, nc)
        domains[d] = {
            "count": dcount,
            "decision_mix": _inherit(dcount, {x: count_cell(dec.get(x, 0), k, len(d_items)) for x in DECISIONS}),
            "competences": _inherit(dcount, {c["id"]: count_cell(comp.get(c["id"], 0), k, len(d_items))
                                             for c in framework.competences_of(d)}),
            "top_themes": _inherit(dcount, [{"theme": t, "label_de": lexicon.THEMES.get(t, (t, t))[0],
                                             "label_en": lexicon.THEMES.get(t, (t, t))[1], **count_cell(m, k)}
                                            for t, m in themes.most_common(6) if m >= k]),
        }

    comp_all = Counter(r.competence_id for _, r in classified)
    blind = sum(1 for _, r in sel if "BLIND_ACCEPTANCE" in r.flags)
    overconf = sum(1 for _, r in sel if "OVERCONFIDENT_REJECT" in r.flags)
    reasons = Counter(a for _, r in abstained for a in r.abstain_reasons)
    verif = Counter(a for lg, _ in sel for a in (lg["verification_actions"] or ["none"]))
    conf_matrix = {}
    for lvl, (lo, hi) in CONF_LEVELS.items():
        row = Counter(lg["decision"] for lg, _ in sel if lo <= lg["self_confidence"] <= hi)
        conf_matrix[lvl] = {x: count_cell(row.get(x, 0), k, n) for x in DECISIONS}

    n_cell = count_cell(n, k)
    n_abst = count_cell(len(abstained), k, n)
    out = {
        "class_code": class_code, "week": week, "k_min_group": k,
        "n_logs": n_cell,
        "n_classified": count_cell(nc, k, n),
        "n_abstained": n_abst,
        "pii_rejections": count_cell(pii_rejections, k),
        "domains": domains,
        "competence_strip": [{"competence_id": c["id"], "domain": c["domain"], **count_cell(comp_all.get(c["id"], 0), k, nc)}
                             for c in framework.load()],
        "blind_acceptance_rate": rate_cell(blind, n, k),
        "overconfident_reject_rate": rate_cell(overconf, n, k),
        "abstention_rate": rate_cell(len(abstained), n, k),
        "abstention_by_reason": _inherit(n_abst, {a: count_cell(reasons.get(a, 0), k, len(abstained)) for a in ABSTAIN_REASONS}),
        "verification_mix": {a: count_cell(verif.get(a, 0), k, n) for a in VERIFS},
        "self_confidence_vs_decision": conf_matrix,
    }
    out = {key: (_inherit(n_cell, v) if key not in ("class_code", "week", "k_min_group", "n_logs", "pii_rejections") else v)
           for key, v in out.items()}  # a hidden class-week total hides everything below it
    out["weeks"] = weeks_of(pairs, class_code)
    return out


def tip_metrics(pairs: Iterable[Pair], class_code: str, week: Optional[str], k: int) -> dict[str, dict]:
    """Metric values for the tips engine. Each metric carries its own n; suppressed if n < k."""
    sel = _filter(pairs, class_code, week)
    n = len(sel)
    classified = [(lg, r) for lg, r in sel if r.status == "classified"]
    nc = len(classified)
    out: dict[str, dict] = {}

    def put(name: str, num: int, denom: int) -> None:
        out[name] = rate_cell(num, denom, k) | {"num_suppressed": 0 < num < k}

    put("blind_acceptance_rate", sum("BLIND_ACCEPTANCE" in r.flags for _, r in sel), n)
    put("abstention_rate", sum(r.status == "abstained" for _, r in sel), n)
    put("overconfident_reject_rate", sum("OVERCONFIDENT_REJECT" in r.flags for _, r in sel), n)
    put("no_verification_rate", sum(all(a == "none" for a in (lg["verification_actions"] or [])) for lg, _ in sel), n)
    rejects = [(lg, r) for lg, r in sel if lg["decision"] == "reject"]
    put("reject_without_reason_rate", sum(len(tokens(lg["reason"])) < 3 for lg, _ in rejects), len(rejects))
    for d in DOMAINS:
        put(f"share_{d}", sum(r.primary_domain == d for _, r in classified), nc)
    cre = [(lg, r) for lg, r in classified if r.primary_domain == "CRE"]
    put("cre_low_edit_share", sum(lg["decision"] == "accept" or (lg["decision"] == "change" and (lg["edit_ratio"] or 0) < 0.1)
                                  for lg, _ in cre), len(cre))
    essays = [(lg, r) for lg, r in sel if lg["task_type"] in ("essay",)]
    put("man1_share_on_essays", sum(r.competence_id == "MAN-1" for _, r in essays), len(essays))
    images = [(lg, r) for lg, r in sel if lg["task_type"] == "image_creation"]
    put("eng5_share_on_images", sum(r.competence_id == "ENG-5" for _, r in images), len(images))
    put("sha2_share", sum(r.competence_id == "SHA-2" for _, r in classified), nc)
    return out


def grade_band(pairs: Iterable[Pair], class_code: str) -> Optional[str]:
    c = Counter(lg["grade_band"] for lg, _ in pairs if lg["class_code"] == class_code)
    return c.most_common(1)[0][0] if c else None
