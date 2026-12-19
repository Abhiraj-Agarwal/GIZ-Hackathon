"""AILit 2026 competence catalog loader (framework-free, pure Python)."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .paths import FRAMEWORK_FILE

DOMAINS: tuple[str, ...] = ("ENG", "CRE", "MAN", "SHA")


@lru_cache(maxsize=1)
def _catalog() -> dict:
    with open(FRAMEWORK_FILE, encoding="utf-8") as fh:
        data = json.load(fh)
    ids = [c["id"] for c in data["competences"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate competence ids in framework file")
    for c in data["competences"]:
        if c["domain"] not in DOMAINS or not c["id"].startswith(c["domain"] + "-"):
            raise ValueError(f"bad competence entry {c['id']}")
    return data


def load() -> list[dict]:
    """Return the 19 competences."""
    return list(_catalog()["competences"])


def domains() -> list[dict]:
    return list(_catalog()["domains"])


def meta() -> dict:
    d = _catalog()
    return {"framework": d["framework"], "source_url": d["source_url"], "accessed": d["accessed"]}


def competence_ids() -> list[str]:
    return [c["id"] for c in load()]


def is_valid_competence(cid: str | None) -> bool:
    return cid is not None and cid in set(competence_ids())


def get(cid: str) -> dict:
    for c in load():
        if c["id"] == cid:
            return c
    raise KeyError(cid)


def domain_of(cid: str) -> str:
    return get(cid)["domain"]


def resolve_domain(name: str) -> str:
    """Map a domain code or alias (incl. the 2025 draft name 'designing_ai') to its code."""
    key = name.strip().lower().replace(" ", "_")
    for d in domains():
        if key == d["code"].lower() or key in d["aliases"] or key == d["name_en"].lower().replace(" ", "_"):
            return d["code"]
    raise KeyError(name)


def domain_name(code: str, lang: str = "en") -> str:
    for d in domains():
        if d["code"] == code:
            return d["name_de"] if lang == "de" else d["name_en"]
    raise KeyError(code)


def competences_of(domain: str) -> list[dict]:
    return [c for c in load() if c["domain"] == domain]


__all__ = [
    "DOMAINS", "load", "domains", "meta", "competence_ids", "is_valid_competence",
    "get", "domain_of", "resolve_domain", "domain_name", "competences_of",
]
