"""Response models for the public API. Every model is class-level or system-level."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel

from app.core.schema import BatchSummary, ClassificationResult, TransparencyLabel


class Health(BaseModel):
    status: str
    version: str
    model_version: str
    model_hash: str
    thresholds_version: str
    llm_provider: str
    offline: bool
    logs_loaded: int
    k_min_group: int


class ClassifyResponse(BaseModel):
    results: list[ClassificationResult]
    summary: BatchSummary
    stored: int


class ClassEntry(BaseModel):
    class_code: str
    logs: dict[str, Any]


class ClassList(BaseModel):
    classes: list[ClassEntry]
    k_min_group: int


class ClassSummary(BaseModel):
    class_code: str
    week: Optional[str]
    k_min_group: int
    n_logs: dict[str, Any]
    n_classified: dict[str, Any]
    n_abstained: dict[str, Any]
    pii_rejections: dict[str, Any]
    domains: dict[str, Any]
    competence_strip: list[dict[str, Any]]
    blind_acceptance_rate: dict[str, Any]
    overconfident_reject_rate: dict[str, Any]
    abstention_rate: dict[str, Any]
    abstention_by_reason: dict[str, Any]
    verification_mix: dict[str, Any]
    self_confidence_vs_decision: dict[str, Any]
    weeks: list[str]
    aggregate_label: TransparencyLabel


class Tip(BaseModel):
    id: str
    fired: bool
    competence_id: str
    domain: str
    competence_short: dict[str, str]
    title: dict[str, str]
    activity: dict[str, str]
    adaptation: dict[str, str]
    materials: dict[str, str]
    minutes: int
    trigger: dict[str, Any]
    why: dict[str, str]
    data_quality: bool
    severity: int
    feedback: dict[str, int]


class TipList(BaseModel):
    class_code: str
    week: Optional[str]
    tips: list[Tip]


class TipFeedbackIn(BaseModel):
    useful: bool


class ValidationItem(BaseModel):
    item_id: str
    reason: str
    decision: str
    ai_tool_type: str
    task_type: str


class ValidationQueue(BaseModel):
    class_code: str
    items: list[ValidationItem]


class ValidationLabelIn(BaseModel):
    label: Optional[str] = None
    agree: Optional[bool] = None


class ValidationAck(BaseModel):
    item_id: str
    stored: bool
    agrees_with_model: bool


class Agreement(BaseModel):
    class_code: str
    n_labelled: int
    raw_agreement: Optional[float]
    kappa: Optional[float]
    overrides: int
    kappa_threshold: float
    status: str
    recommendation: dict[str, str]


class ExampleOut(BaseModel):
    kind: str
    log: dict[str, Any]
    result: ClassificationResult
