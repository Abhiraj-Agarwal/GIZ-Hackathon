"""Template rationales (DE + EN) built only from computed facts and evidence spans.
An optional LLM may paraphrase them; the paraphrase must pass grounding.validate_paraphrase,
otherwise the template is kept and the fallback is counted."""
from __future__ import annotations

from collections import Counter
from typing import Callable, Optional

from . import framework, grounding
from .schema import Evidence, Rationale

REASON_TEXT = {
    "LOW_CONFIDENCE": ("die Modellsicherheit ist zu niedrig", "model confidence is too low"),
    "LOW_MARGIN": ("zwei Bereiche liegen fast gleichauf", "two domains are almost tied"),
    "INSUFFICIENT_EVIDENCE": ("die Begründung ist zu kurz und es gab keine Prüfhandlung", "the reason is too short and no verification was logged"),
    "CONFLICTING_SIGNALS": ("Regeln und statistisches Modell widersprechen sich", "rules and statistical model disagree"),
    "OUT_OF_SCOPE": ("die Begründung bezieht sich nicht auf die KI-Ausgabe", "the reason is not about the AI output"),
    "PII_DETECTED": ("personenbezogene Daten erkannt", "personal data detected"),
}
FLAG_TEXT = {
    "BLIND_ACCEPTANCE": ("Muster: schnelle Annahme ohne Begründung oder Prüfung", "pattern: fast acceptance without reason or check"),
    "OVERCONFIDENT_REJECT": ("Muster: sehr sichere Ablehnung ohne Begründung", "pattern: very confident rejection without reason"),
    "AMBIGUOUS_MULTI_DOMAIN": ("die Begründung passt zu zwei Bereichen", "the reason fits two domains"),
}
DECISION_TEXT = {"accept": ("angenommen", "accepted"), "change": ("geändert", "changed"), "reject": ("abgelehnt", "rejected")}

_fallbacks: Counter = Counter()


def fallback_stats() -> dict[str, int]:
    return dict(_fallbacks)


def _cap(text: str) -> str:
    """Flag phrases are appended as their own sentence, so they start with a capital."""
    return text[:1].upper() + text[1:]


def _quote_list(evs: list[Evidence], lang: str) -> str:
    q = [f"\u201c{e.span}\u201d" for e in evs]
    if not q:
        return ""
    joiner = " und " if lang == "de" else " and "
    return q[0] if len(q) == 1 else ", ".join(q[:-1]) + joiner + q[-1]


def build(status: str, *, domain: Optional[str], competence_id: Optional[str], confidence: float,
          decision: str, evidence: list[Evidence], abstain_reasons: list[str], flags: list[str],
          pii_categories: Optional[list[str]] = None, secondary: Optional[str] = None) -> tuple[str, str]:
    reason_evs: list[Evidence] = []
    pool = [e for e in evidence if e.field == "reason" and (status == "classified" or e.cue_id)]  # abstained: lexicon cues only
    for e in sorted(pool, key=lambda e: (-e.weight, -(e.end - e.start))):
        low = e.span.lower()
        if any(low in q.span.lower() or q.span.lower() in low for q in reason_evs):
            continue  # no duplicate or nested quotes
        reason_evs.append(e)
        if len(reason_evs) == 2:
            break
    verif = [e for e in evidence if e.field == "verification_actions"]
    dec_de, dec_en = DECISION_TEXT[decision]

    if status == "rejected_pii":
        cats = ", ".join(pii_categories or [])
        return (f"Eintrag verworfen: personenbezogene Daten erkannt ({cats}). Der Text wurde nicht gespeichert.",
                f"Log rejected: personal data detected ({cats}). The text was not stored.")

    flag_de = "; ".join(FLAG_TEXT[f][0] for f in flags)
    flag_en = "; ".join(FLAG_TEXT[f][1] for f in flags)

    if status == "abstained":
        why_de = "; ".join(REASON_TEXT[r][0] for r in abstain_reasons)
        why_en = "; ".join(REASON_TEXT[r][1] for r in abstain_reasons)
        de = f"Kein Bereich zugeordnet ({why_de})."
        en = f"No domain assigned ({why_en})."
        if secondary and domain:
            de += f" Kandidaten: {framework.domain_name(domain, 'de')} oder {framework.domain_name(secondary, 'de')}."
            en += f" Candidates: {framework.domain_name(domain, 'en')} or {framework.domain_name(secondary, 'en')}."
        if reason_evs:
            de += f" Hinweise in der Begründung: {_quote_list(reason_evs, 'de')}."
            en += f" Cues in the reason: {_quote_list(reason_evs, 'en')}."
        if flags:
            de += f" {_cap(flag_de)}."
            en += f" {_cap(flag_en)}."
        de += " Bitte durch die Lehrkraft prüfen."
        en += " Please have a teacher review this item."
        return de, en

    comp = framework.get(competence_id)
    pct = round(confidence * 100)
    de = (f"Zugeordnet zu {framework.domain_name(domain, 'de')} ({competence_id}: {comp['short_de']}), "
          f"Sicherheit {pct} %. Entscheidung: {dec_de}.")
    en = (f"Assigned to {framework.domain_name(domain, 'en')} ({competence_id}: {comp['short_en']}), "
          f"confidence {pct}%. Decision: {dec_en}.")
    if reason_evs:
        de += f" Belege in der Begründung: {_quote_list(reason_evs, 'de')}."
        en += f" Evidence in the reason: {_quote_list(reason_evs, 'en')}."
    if verif:
        de += f" Prüfhandlung: {verif[0].span}."
        en += f" Verification: {verif[0].span}."
    if flags:
        de += f" {_cap(flag_de)}."
        en += f" {_cap(flag_en)}."
    return de, en


def make(status: str, *, evidence: list[Evidence], competence_id: Optional[str],
         paraphraser: Optional[Callable[[str, str], Optional[str]]] = None, **kw) -> Rationale:
    de, en = build(status, competence_id=competence_id, evidence=evidence, **kw)
    generated_by = "template"
    if paraphraser is not None and status == "classified":
        new_de, new_en = paraphraser(de, "de"), paraphraser(en, "en")
        ok = all(p is not None and grounding.validate_paraphrase(p, t, evidence, competence_id).ok
                 for p, t in ((new_de, de), (new_en, en)))
        if ok:
            de, en, generated_by = new_de, new_en, "llm_validated"
            _fallbacks["llm_accepted"] += 1
        else:
            _fallbacks["template_fallback"] += 1
    return Rationale(text_de=de, text_en=en, evidence=evidence, competence_ref=competence_id, generated_by=generated_by)
