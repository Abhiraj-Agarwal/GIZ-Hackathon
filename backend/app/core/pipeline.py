"""End-to-end classification pipeline (framework-free):

    raw record -> PII guard -> schema -> lexicon + calibrated LR -> abstention/flags
               -> evidence + grounding check -> rationale -> transparency label

Raw text of PII-rejected logs is never stored, returned or logged.
"""
from __future__ import annotations

import json
import logging
import threading
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Optional

import joblib
from pydantic import ValidationError

from . import abstention, flags as flagmod, framework, grounding, pii_guard, rationale, transparency
from .classifier import CompetenceModel
from .config import Thresholds, load_thresholds
from .paths import MODEL_CARD_FILE, MODEL_FILE
from .schema import (AbstainReason, BatchSummary, ClassificationResult, ClassificationStatus, DecisionLog,
                     Evidence)

log = logging.getLogger("navigator.pipeline")
DOMAINS = list(framework.DOMAINS)


@dataclass
class BatchOutput:
    results: list[ClassificationResult]
    summary: BatchSummary
    logs: list[dict] = field(default_factory=list)  # validated, PII-free logs aligned with non-PII results


class Engine:
    def __init__(self, model: CompetenceModel, card: dict, thresholds: Optional[Thresholds] = None,
                 paraphraser: Optional[Callable[[str, str], Optional[str]]] = None):
        self.model = model
        self.card = card
        self.thr = thresholds or load_thresholds()
        self.paraphraser = paraphraser
        self.pii_rejections: Counter = Counter()  # class_code -> count (aggregate only)
        self.grounding_failures = 0
        self._labels: dict = {}

    # ------------------------------------------------------------------ helpers
    @property
    def model_version(self) -> str:
        return self.card["model_version"]

    @property
    def data_hash(self) -> str:
        return self.card["data_hash"]

    def _label(self, status: str, band: str):
        key = (status, band)
        if key not in self._labels:
            self._labels[key] = self._make_label(status, band)
        return self._labels[key]

    def _make_label(self, status: str, band: str):
        return transparency.make_label(model_version=self.model_version, data_hash=self.data_hash,
                                       n_train=self.card["n_train"], output_status=status, confidence_band=band,
                                       llm_paraphrase=self.paraphraser is not None, k_min_group=self.thr.k_min_group)

    def _evidence(self, row: dict, pred, domain: str) -> list[Evidence]:
        evs: list[Evidence] = []
        taken: list[tuple[int, int]] = []
        for h in pred.hits:
            w = h.weight if h.domain == domain else round(h.weight * 0.25, 4)
            evs.append(Evidence(field="reason", span=h.span, start=h.start, end=h.end, cue_id=h.cue_id, weight=w))
            taken.append((h.start, h.end))
        for span, s, e, c in self.model.top_lr_terms(row, domain):
            if not any(s < te and e > ts for ts, te in taken):
                evs.append(Evidence(field="reason", span=span, start=s, end=e, cue_id=None, weight=c))
                taken.append((s, e))
        for a in row.get("verification_actions") or []:
            if a != "none":
                evs.append(grounding.structured_evidence(row, "verification_actions", a, 0.5))
        evs.append(grounding.structured_evidence(row, "decision", row["decision"], 0.2))
        return evs

    # ------------------------------------------------------------------ core
    def _rejected(self, record: dict, categories: list[str]) -> ClassificationResult:
        code = record.get("class_code") if isinstance(record.get("class_code"), str) else None
        code = code if code and len(code) <= 12 and code.replace("-", "").isalnum() else "unknown"
        self.pii_rejections[code] += 1
        raw_id = record.get("log_id")
        log_id = raw_id if isinstance(raw_id, str) and raw_id.replace("-", "").isalnum() and len(raw_id) <= 64 else str(uuid.uuid4())
        de, en = rationale.build("rejected_pii", domain=None, competence_id=None, confidence=0.0,
                                 decision=record.get("decision") if record.get("decision") in ("accept", "change", "reject") else "reject",
                                 evidence=[], abstain_reasons=[], flags=[], pii_categories=categories)
        log.info("pii rejection: categories=%s", ",".join(categories))  # categories only, never text
        return ClassificationResult(
            log_id=log_id, status=ClassificationStatus.rejected_pii, domain_probs={}, confidence=0.0, margin=0.0,
            abstain_reasons=[AbstainReason.PII_DETECTED], flags=[],
            rationale=rationale.Rationale(text_de=de, text_en=en, evidence=[], competence_ref=None, generated_by="template"),
            transparency_label=self._label("rejected_pii", "not_applicable"), model_version=self.model_version,
            data_hash=self.data_hash, thresholds_version=self.thr.version)

    def _classify_valid(self, row: dict, pred=None, paraphrase: bool = True) -> ClassificationResult:
        pred = pred if pred is not None else self.model.predict(row, alpha=self.thr.alpha)
        dec = abstention.decide(row, pred.p, pred.p_lr, pred.p_rules, pred.hits, self.thr)
        fl = flagmod.compute(row, self.thr, ambiguous=dec.ambiguous)
        status = ClassificationStatus.abstained if dec.abstain else ClassificationStatus.classified
        domain = dec.top
        evidence = self._evidence(row, pred, domain)
        competence = self.model.best_competence(pred, domain) if status == ClassificationStatus.classified else None
        report = grounding.validate_evidence(row, evidence, competence)
        if not report.ok:  # defensive: never ship ungrounded evidence
            self.grounding_failures += 1
            evidence = [e for e in evidence if grounding.validate_evidence(row, [e], None).ok]
        secondary = (dec.alt or dec.second) if dec.ambiguous else None
        primary = domain if status == ClassificationStatus.classified or dec.ambiguous else None
        band = abstention.confidence_band(dec.confidence, dec.abstain, self.thr)
        rat = rationale.make(status.value, evidence=evidence, competence_id=competence,
                             paraphraser=self.paraphraser if paraphrase else None,
                             domain=primary, confidence=dec.confidence, decision=row["decision"],
                             abstain_reasons=[r.value for r in dec.reasons], flags=[f.value for f in fl],
                             secondary=secondary)
        return ClassificationResult(
            log_id=row["log_id"], status=status, primary_domain=primary, competence_id=competence,
            secondary_domain=secondary, domain_probs={d: round(pred.p[d], 12) for d in DOMAINS},
            confidence=dec.confidence, margin=dec.margin, abstain_reasons=dec.reasons, flags=fl, rationale=rat,
            transparency_label=self._label(status.value, band), model_version=self.model_version,
            data_hash=self.data_hash, thresholds_version=self.thr.version)

    def _screen(self, record: dict) -> tuple[str, object]:
        """PII guard first, then schema. Returns ('pii'|'invalid'|'ok', payload)."""
        pii = pii_guard.scan_record(record)
        if pii.detected:
            return "pii", self._rejected(record, pii.categories)
        try:
            return "ok", DecisionLog.model_validate(record).model_dump(mode="json")
        except ValidationError as e:
            errs = [{"loc": ".".join(str(x) for x in err["loc"]), "type": err["type"]}
                    for err in e.errors(include_input=False, include_url=False)]
            return "invalid", {"errors": errs}

    def classify_records(self, records: list[dict], paraphrase: bool = True) -> BatchOutput:
        """`paraphrase=False` keeps the template rationale even when an LLM is configured (used for the startup
        demo load, so 480 logs never mean 960 network calls before the server answers)."""
        screened: list[tuple[int, str, object]] = []
        for i, rec in enumerate(records):
            if not isinstance(rec, dict):
                screened.append((i, "invalid", {"errors": [{"loc": "", "type": "not_an_object"}]}))
            else:
                kind, payload = self._screen(rec)
                screened.append((i, kind, payload))
        valid_rows = [p for _, k, p in screened if k == "ok"]
        preds = iter(self.model.predict_many(valid_rows, alpha=self.thr.alpha))
        results: list[ClassificationResult] = []
        logs: list[dict] = []
        invalid: list[dict] = []
        for i, kind, payload in screened:
            if kind == "pii":
                results.append(payload)
            elif kind == "invalid":
                invalid.append({"row": i, **payload})
            else:
                res = self._classify_valid(payload, next(preds), paraphrase=paraphrase)
                if res is not None:
                    results.append(res)
                    logs.append(payload)
        return BatchOutput(results=results, summary=summarise(results, invalid), logs=logs)


def summarise(results: list[ClassificationResult], invalid: list[dict] | None = None) -> BatchSummary:
    invalid = invalid or []
    st = Counter(r.status for r in results)
    by_domain = Counter(r.primary_domain for r in results if r.status == ClassificationStatus.classified)
    fl = Counter(f for r in results for f in r.flags)
    return BatchSummary(
        n_total=len(results) + len(invalid), n_classified=st[ClassificationStatus.classified],
        n_abstained=st[ClassificationStatus.abstained], n_rejected_pii=st[ClassificationStatus.rejected_pii],
        n_invalid=len(invalid), by_domain={d: by_domain.get(d, 0) for d in DOMAINS},
        flags={f.value if hasattr(f, "value") else str(f): n for f, n in fl.items()}, invalid_rows=invalid[:50])


# ---------------------------------------------------------------------- singleton
_engine: Optional[Engine] = None
_lock = threading.Lock()


def load_engine(paraphraser=None, thresholds: Optional[Thresholds] = None) -> Engine:
    if not MODEL_FILE.exists():
        raise FileNotFoundError(f"model artifact missing: {MODEL_FILE} — run `make train` first")
    model = joblib.load(MODEL_FILE)
    card = json.loads(MODEL_CARD_FILE.read_text(encoding="utf-8"))
    return Engine(model, card, thresholds=thresholds, paraphraser=paraphraser)


def get_engine() -> Engine:
    global _engine
    with _lock:
        if _engine is None:
            from app.llm.provider import get_paraphraser
            _engine = load_engine(paraphraser=get_paraphraser())
        return _engine


def classify_records(records: list[dict]) -> BatchOutput:
    return get_engine().classify_records(records)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
