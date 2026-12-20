"""Abstention: the system says when it does not know. Thresholds come from config/thresholds.yaml."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import lexicon
from .config import Thresholds
from .features import tokens
from .schema import AbstainReason


@dataclass
class AbstentionDecision:
    reasons: list[AbstainReason] = field(default_factory=list)
    ambiguous: bool = False
    top: str | None = None
    second: str | None = None
    alt: str | None = None  # the other candidate domain when the reason fits two (shown as secondary_domain)
    confidence: float = 0.0
    margin: float = 0.0

    @property
    def abstain(self) -> bool:
        return bool(self.reasons)


def has_verification(log: dict) -> bool:
    return any(a != "none" for a in log.get("verification_actions") or [])


def decide(log: dict, p: dict[str, float], p_lr: dict[str, float], p_rules: dict[str, float],
           hits: list[lexicon.CueHit], thr: Thresholds) -> AbstentionDecision:
    ranked = sorted(p.items(), key=lambda kv: (-kv[1], kv[0]))
    (top, p1), (second, p2) = ranked[0], ranked[1]
    d = AbstentionDecision(top=top, second=second, confidence=p1, margin=p1 - p2)
    reason = log.get("reason") or ""
    n_tok = len(tokens(reason))

    from .flags import is_generic  # local import: flags and abstention share thresholds, not state
    if (n_tok < thr.min_reason_tokens or is_generic(reason, thr)) and not has_verification(log):
        d.reasons.append(AbstainReason.INSUFFICIENT_EVIDENCE)
    elif n_tok >= thr.min_reason_tokens and not hits and not lexicon.in_scope(reason):
        d.reasons.append(AbstainReason.OUT_OF_SCOPE)

    if p1 < thr.tau:
        d.reasons.append(AbstainReason.LOW_CONFIDENCE)
    if d.margin < thr.delta:
        d.reasons.append(AbstainReason.LOW_MARGIN)
        no_content = AbstainReason.INSUFFICIENT_EVIDENCE in d.reasons or AbstainReason.OUT_OF_SCOPE in d.reasons
        if p1 > thr.ambiguous_min_prob and p2 > thr.ambiguous_min_prob and hits and not no_content:
            d.ambiguous = True  # the reason genuinely fits two domains (an empty reason fits none)
            d.alt = second

    lr_top = max(sorted(p_lr), key=lambda k: p_lr[k])
    if hits:
        rules_top = max(sorted(p_rules), key=lambda k: p_rules[k])
        if rules_top != lr_top and p_rules[rules_top] >= thr.conflict_min_strength and p_lr[lr_top] >= thr.conflict_min_strength:
            d.reasons.append(AbstainReason.CONFLICTING_SIGNALS)
            # The cue words point to one domain and the model to another: the reason fits two domains. This only
            # names the case (flag + second domain); the abstention above is what sends it to the teacher.
            no_content = AbstainReason.INSUFFICIENT_EVIDENCE in d.reasons or AbstainReason.OUT_OF_SCOPE in d.reasons
            if not no_content:
                d.ambiguous = True
                d.alt = lr_top if rules_top == top else rules_top
    return d


def confidence_band(confidence: float, abstained: bool, thr: Thresholds) -> str:
    if abstained:
        return "abstained"
    if confidence >= thr.band_high:
        return "high"
    if confidence >= thr.tau:
        return "medium"
    return "low"
