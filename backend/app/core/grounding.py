"""Grounding: every piece of evidence must be literally present in the log, every competence id
must exist, and a rationale may only quote evidence text. LLM paraphrases are checked here."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import framework
from .schema import Evidence

QUOTE_RE = re.compile(r"[\"“„«»”]([^\"“„«»”]{1,200})[\"“„«»”]")
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
COMP_ID_RE = re.compile(r"\b(ENG|CRE|MAN|SHA)-\d\b")


def field_text(log: dict, field_name: str) -> str:
    """String form of a log field that evidence offsets refer to."""
    v = log.get(field_name)
    if isinstance(v, list):
        return ",".join(str(x) for x in v)
    if v is None:
        return ""
    return str(v)


def structured_evidence(log: dict, field_name: str, value: str, weight: float) -> Evidence:
    text = field_text(log, field_name)
    start = text.find(value)
    if start < 0:
        raise ValueError(f"{value!r} not in {field_name}")
    return Evidence(field=field_name, span=value, start=start, end=start + len(value), cue_id=None, weight=weight)


@dataclass
class GroundingReport:
    ok: bool
    errors: list[str] = field(default_factory=list)


def validate_evidence(log: dict, evidence: list[Evidence], competence_id: str | None) -> GroundingReport:
    errors: list[str] = []
    for ev in evidence:
        text = field_text(log, ev.field)
        if not (0 <= ev.start <= ev.end <= len(text)) or text[ev.start:ev.end] != ev.span:
            errors.append(f"span mismatch in {ev.field}[{ev.start}:{ev.end}]")
    if competence_id is not None and not framework.is_valid_competence(competence_id):
        errors.append(f"unknown competence {competence_id}")
    return GroundingReport(not errors, errors)


def quotes(text: str) -> list[str]:
    return [m.group(1) for m in QUOTE_RE.finditer(text or "")]


def validate_rationale_text(text: str, evidence: list[Evidence]) -> GroundingReport:
    spans = [e.span for e in evidence]
    errors = [f"quote not in evidence: {q[:40]!r}" for q in quotes(text) if not any(q == s or q in s for s in spans)]
    return GroundingReport(not errors, errors)


def validate_paraphrase(paraphrase: str, template: str, evidence: list[Evidence], competence_id: str | None) -> GroundingReport:
    """An LLM paraphrase is accepted only if it adds no quotes, numbers or competence ids and keeps the id."""
    errors = validate_rationale_text(paraphrase, evidence).errors
    allowed_numbers = set(NUMBER_RE.findall(template)) | {n for e in evidence for n in NUMBER_RE.findall(e.span)}
    for n in NUMBER_RE.findall(paraphrase):
        if n not in allowed_numbers:
            errors.append(f"new number {n}")
    found_ids = {m.group(0) for m in COMP_ID_RE.finditer(paraphrase)}
    if competence_id and competence_id not in found_ids:
        errors.append("competence id dropped")
    extra = found_ids - ({competence_id} if competence_id else set())
    if extra:
        errors.append(f"new competence ids {sorted(extra)}")
    return GroundingReport(not errors, errors)
