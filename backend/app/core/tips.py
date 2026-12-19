"""Next-lesson tips: a transparent rule table (data/tips/tips.yaml) over class-level metrics.
Never fires on suppressed cells; never invents a weakness (positive tip when nothing fires)."""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

import yaml

from . import framework
from .paths import TIPS_FILE

OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b, ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b}


@lru_cache(maxsize=1)
def table() -> dict:
    with open(TIPS_FILE, encoding="utf-8") as fh:
        t = yaml.safe_load(fh)
    for r in t["rules"]:
        if not framework.is_valid_competence(r["competence_id"]):
            raise ValueError(f"tip {r['id']}: unknown competence {r['competence_id']}")
    return t


def _band_group(grade_band: Optional[str]) -> str:
    return "lower" if grade_band in ("5-6", "7-8") else "upper"


def _render(rule: dict, value: float, n: int, band: Optional[str], fired: bool, **extra) -> dict:
    comp = framework.get(rule["competence_id"])
    fmt = {"value": f"{value:.0%}" if value is not None else "–", "n": n, **extra}
    adapt = rule.get("adapt", {}).get(_band_group(band), {"de": "", "en": ""})
    return {
        "id": rule["id"], "fired": fired, "competence_id": rule["competence_id"], "domain": comp["domain"],
        "competence_short": {"de": comp["short_de"], "en": comp["short_en"]},
        "title": rule["title"], "activity": rule["activity"], "adaptation": adapt,
        "materials": rule.get("materials", {"de": "", "en": ""}), "minutes": rule.get("minutes", 15),
        "trigger": {"metric": rule.get("metric"), "op": rule.get("op"), "threshold": rule.get("threshold"),
                    "value": value, "n": n},
        "why": {lang: rule["why"][lang].format(**{k: (v[lang] if isinstance(v, dict) else v) for k, v in fmt.items()})
                for lang in ("de", "en")},
        "data_quality": bool(rule.get("data_quality", False)),
        "severity": rule.get("severity", 0),
    }


def evaluate(metrics: dict[str, dict], grade_band: Optional[str] = None, domain_shares: Optional[dict] = None,
             limit: int = 3) -> list[dict]:
    t = table()
    fired = []
    for rule in t["rules"]:
        cell = metrics.get(rule["metric"])
        if not cell or cell.get("suppressed") or cell.get("n", 0) < rule["min_n"]:
            continue
        if OPS[rule["op"]](cell["value"], rule["threshold"]):
            fired.append((rule["severity"] * cell["n"], rule, cell))
    fired.sort(key=lambda x: (-x[0], x[1]["id"]))
    out = [_render(r, c["value"], c["n"], grade_band, True) for _, r, c in fired[:limit]]
    if not out:
        n = max((c.get("n", 0) for c in metrics.values() if not c.get("suppressed")), default=0)
        strongest: dict | str = "–"
        if domain_shares:
            visible = {d: v for d, v in domain_shares.items() if v is not None}
            if visible:
                d = max(sorted(visible), key=lambda x: visible[x])
                strongest = {"de": framework.domain_name(d, "de"), "en": framework.domain_name(d, "en")}
        pos = dict(t["positive"])
        rendered = _render(pos | {"metric": None}, None, n, grade_band, False, strongest=strongest)
        out = [rendered]
    return out
