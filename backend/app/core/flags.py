"""Behaviour flags, independent of the domain decision. A flag describes a single decision
pattern and only ever feeds class-level rates; it is never a judgement about a pupil."""
from __future__ import annotations

from .config import Thresholds
from .features import tokens
from .schema import Flag

# Tokens that carry no reasoning ("jo passt", "yeah fine"): used for short generic reasons.
GENERIC_TOKENS = {
    "ok", "okay", "k", "kk", "passt", "schon", "jo", "ja", "jap", "yes", "yeah", "yep", "ya", "fine", "good", "gut",
    "looks", "seems", "sieht", "aus", "right", "richtig", "stimmt", "alles", "egal", "whatever", "idk", "keine",
    "ahnung", "no", "idea", "is", "ist", "it", "es", "sounds", "klingt", "cool", "nice", "super", "top", "mhm",
}


def is_generic(reason: str, thr: Thresholds) -> bool:
    r = (reason or "").strip().lower().rstrip(".!")
    if r in thr.generic_reasons:
        return True
    toks = tokens(r)
    return len(toks) <= 4 and all(t in GENERIC_TOKENS for t in toks)


def no_verification(log: dict) -> bool:
    acts = log.get("verification_actions") or []
    return all(a == "none" for a in acts)


def compute(log: dict, thr: Thresholds, ambiguous: bool = False) -> list[Flag]:
    flags: list[Flag] = []
    reason = log.get("reason") or ""
    if (log["decision"] == "accept" and is_generic(reason, thr) and no_verification(log)
            and log["decision_time_bucket"] == thr.blind_time_bucket):
        flags.append(Flag.BLIND_ACCEPTANCE)
    if (log["decision"] == "reject" and log["self_confidence"] >= thr.overconf_min_conf
            and not reason.strip() and no_verification(log)):
        flags.append(Flag.OVERCONFIDENT_REJECT)
    if ambiguous:
        flags.append(Flag.AMBIGUOUS_MULTI_DOMAIN)
    return flags


def blind_acceptance_strength(log: dict, thr: Thresholds) -> str:
    """'strong' when the pupil was also very sure (confidence >= 4) - class-level signal only."""
    return "strong" if log["self_confidence"] >= thr.blind_strong_conf else "weak"
