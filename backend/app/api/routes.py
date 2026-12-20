"""HTTP routes. Thin layer over app.core. There is deliberately NO endpoint returning anything per pupil."""
from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, Response

from app import __version__
from app.core import aggregate, db, framework, io, pipeline, tips, transparency, validation
from app.core.paths import REPORTS_DIR
from app.core.store import STORE
from app.llm import provider

from .models import (Agreement, ClassifyResponse, ClassList, ClassSummary, ExampleOut, Health, TipFeedbackIn,
                     TipList, ValidationAck, ValidationLabelIn, ValidationQueue)

router = APIRouter(prefix="/api")


def _engine():
    return pipeline.get_engine()


def _k() -> int:
    return _engine().thr.k_min_group


def _known_class(code: str) -> None:
    if code not in {lg["class_code"] for lg, _ in STORE.pairs()}:
        raise HTTPException(404, "unknown class code")


def _pii_count(code: str) -> int:
    return db.get_counter(code, "pii_rejections")


@router.get("/health", response_model=Health)
def health() -> Health:
    e = _engine()
    return Health(status="ok", version=__version__, model_version=e.model_version, model_hash=e.data_hash,
                  thresholds_version=e.thr.version, llm_provider=provider.provider_name(), offline=provider.is_offline(),
                  logs_loaded=len(STORE), k_min_group=e.thr.k_min_group)


@router.get("/framework")
def get_framework() -> dict:
    return {"meta": framework.meta(), "domains": framework.domains(), "competences": framework.load()}


@router.post("/classify", response_model=ClassifyResponse)
async def classify(request: Request, store: bool = Query(True, description="add classified logs to the dashboard")) -> ClassifyResponse:
    ctype = request.headers.get("content-type", "")
    try:
        if ctype.startswith("multipart/form-data"):
            form = await request.form()
            up = form.get("file")
            if up is None or not hasattr(up, "read"):
                raise HTTPException(400, "multipart upload needs a 'file' field")
            records = io.parse(await up.read(), filename=up.filename or "", content_type=up.content_type or "")
        else:
            records = io.parse(await request.body(), content_type=ctype)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise HTTPException(400, f"could not parse upload: {e}") from None
    if len(records) > 5000:
        raise HTTPException(413, "max 5000 logs per upload")
    e = _engine()
    out = e.classify_records(records)
    # flush the aggregate PII counter per class (class code + count only; never content)
    for code, n in list(e.pii_rejections.items()):
        if n:
            db.bump_counter(code, "pii_rejections", n)
    e.pii_rejections.clear()
    stored = STORE.add(out) if store else 0
    return ClassifyResponse(results=out.results, summary=out.summary, stored=stored)


@router.get("/classes", response_model=ClassList)
def classes() -> ClassList:
    return ClassList(classes=aggregate.class_list(STORE.pairs(), _k()), k_min_group=_k())


@router.get("/classes/{class_code}/summary", response_model=ClassSummary)
def class_summary(class_code: str, week: Optional[str] = None) -> ClassSummary:
    _known_class(class_code)
    e = _engine()
    s = aggregate.summary(STORE.pairs(), class_code, week, _k(), pii_rejections=_pii_count(class_code))
    label = e._label("class_aggregate", "not_applicable")
    return ClassSummary(**s, aggregate_label=label)


@router.get("/classes/{class_code}/tips", response_model=TipList)
def class_tips(class_code: str, week: Optional[str] = None) -> TipList:
    _known_class(class_code)
    pairs = STORE.pairs()
    metrics = aggregate.tip_metrics(pairs, class_code, week, _k())
    shares = {d: (None if metrics[f"share_{d}"].get("suppressed") else metrics[f"share_{d}"]["value"])
              for d in framework.DOMAINS}
    out = tips.evaluate(metrics, aggregate.grade_band(pairs, class_code), shares)
    fb = db.tip_feedback_counts(class_code)
    for t in out:
        t["feedback"] = fb.get(t["id"], {"useful": 0, "not_useful": 0})
    return TipList(class_code=class_code, week=week, tips=out)


@router.post("/classes/{class_code}/tips/{tip_id}/feedback")
def tip_feedback(class_code: str, tip_id: str, body: TipFeedbackIn) -> dict:
    _known_class(class_code)
    if tip_id not in {r["id"] for r in tips.table()["rules"]} | {tips.table()["positive"]["id"]}:
        raise HTTPException(404, "unknown tip")
    return db.tip_feedback(class_code, tip_id, body.useful)


@router.get("/transparency/system")
def transparency_system(format: str = Query("json", pattern="^(json|md)$"), lang: str = Query("en", pattern="^(de|en)$")):
    label = _engine()._label("system", "not_applicable")
    if format == "md":
        return PlainTextResponse(transparency.to_markdown(label, lang), media_type="text/markdown; charset=utf-8")
    return label


@router.get("/transparency/example", response_model=ExampleOut, responses={204: {"description": "no example (optional=true)"}})
def transparency_example(kind: str = Query("classified", pattern="^(classified|abstained|ambiguous|blind)$"),
                         optional: bool = False):
    """One synthetic demo log + its full classification, to show a grounded rationale.
    Picks the most informative case deterministically (most reason evidence, then longest reason, then log id).
    With optional=true a kind that has no case answers 204 instead of 404 (the dashboard asks for every kind)."""
    def n_reason_ev(r):
        return sum(e.field == "reason" for e in r.rationale.evidence)

    def ok(lg, r) -> bool:
        if kind == "classified":
            return r.status == "classified" and r.confidence >= 0.8
        if kind == "ambiguous":
            return "AMBIGUOUS_MULTI_DOMAIN" in r.flags
        if kind == "blind":
            return "BLIND_ACCEPTANCE" in r.flags
        return (r.status == "abstained" and n_reason_ev(r) >= 1 and len(lg["reason"].split()) >= 6
                and not {"INSUFFICIENT_EVIDENCE", "OUT_OF_SCOPE"} & {a.value for a in r.abstain_reasons})

    cands = [(lg, r) for lg, r in STORE.pairs() if ok(lg, r)]
    if kind == "abstained":
        # Prefer an abstention that is not also the two-domain case, so the dashboard's cases differ.
        plain = [(lg, r) for lg, r in cands if "AMBIGUOUS_MULTI_DOMAIN" not in r.flags]
        cands = plain or cands
    if not cands:
        if optional:
            return Response(status_code=204)
        raise HTTPException(404, "no example of that kind in the current data")
    lg, r = sorted(cands, key=lambda p: (-n_reason_ev(p[1]), -len(p[0]["reason"]), p[0]["log_id"]))[0]
    shown = {k: lg[k] for k in ("reason", "decision", "ai_tool_type", "task_type", "verification_actions",
                                 "decision_time_bucket", "self_confidence", "edit_ratio", "lang")}
    return ExampleOut(kind=kind, log=shown, result=r)


@router.get("/metrics")
def metrics() -> dict:
    p = REPORTS_DIR / "metrics.json"
    if not p.exists():
        raise HTTPException(404, "run `make eval` first")
    m = json.loads(p.read_text(encoding="utf-8"))
    g = m["golden"]
    keep = ("n_logs", "n_domain_labelled", "selective_accuracy", "coverage", "accuracy_all", "macro_f1_all",
            "ece_before_calibration_raw_lr", "ece_calibrated_lr", "ece_final_ensemble", "reliability_bins",
            "reliability_bins_raw_lr", "risk_coverage", "abstain_reasons", "bootstrap_95ci", "abstention_precision",
            "grounding_pass_rate")
    return {"model_version": m["model_version"], "thresholds": m["thresholds"], "targets": m["targets"],
            "targets_met": m["targets_met"], "golden": {k: g[k] for k in keep}, "pii": m["pii"],
            "synthetic_in_sample": {k: m["synthetic_in_sample"][k] for k in ("selective_accuracy", "coverage", "risk_coverage")}}


@router.post("/validation/{class_code}/sample", response_model=ValidationQueue)
def validation_sample(class_code: str, n: int = Query(10, ge=2, le=30)) -> ValidationQueue:
    _known_class(class_code)
    items = validation.sample(STORE.pairs(), class_code, n=n, band_high=_engine().thr.band_high)
    return ValidationQueue(class_code=class_code, items=items)


@router.post("/validation/items/{item_id}", response_model=ValidationAck)
def validation_label(item_id: str, body: ValidationLabelIn) -> ValidationAck:
    try:
        return ValidationAck(**validation.submit(item_id, body.label, body.agree))
    except KeyError:
        raise HTTPException(404, "unknown or already labelled item") from None
    except ValueError as e:
        raise HTTPException(422, str(e)) from None


@router.get("/validation/{class_code}/agreement", response_model=Agreement)
def validation_agreement(class_code: str) -> Agreement:
    _known_class(class_code)
    return Agreement(**validation.agreement(class_code, _engine().thr.tau))
