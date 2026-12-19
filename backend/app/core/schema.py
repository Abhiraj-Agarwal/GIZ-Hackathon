"""Data contracts (Pydantic v2). Inputs use extra="forbid" so identity fields are rejected."""
from __future__ import annotations

import re
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Domain = Literal["ENG", "CRE", "MAN", "SHA"]
DOMAIN_CODES: tuple[str, ...] = ("ENG", "CRE", "MAN", "SHA")

CLASS_CODE_RE = re.compile(r"^[A-Z0-9]{2,6}-\d{4}$")
ISO_WEEK_RE = re.compile(r"^\d{4}-W(0[1-9]|[1-4]\d|5[0-3])$")


class Subject(str, Enum):
    Deutsch = "Deutsch"
    Mathe = "Mathe"
    Englisch = "Englisch"
    Geschichte = "Geschichte"
    Biologie = "Biologie"
    Kunst = "Kunst"
    Informatik = "Informatik"
    Ethik = "Ethik"
    Sonstiges = "Sonstiges"


class TaskType(str, Enum):
    essay = "essay"
    research = "research"
    homework_check = "homework_check"
    image_creation = "image_creation"
    translation = "translation"
    coding = "coding"
    presentation = "presentation"
    recommendation_feed = "recommendation_feed"


class ToolType(str, Enum):
    chatbot = "chatbot"
    image_generator = "image_generator"
    translator = "translator"
    recommender = "recommender"
    code_assistant = "code_assistant"
    search_summary = "search_summary"


class VerificationAction(str, Enum):
    checked_source = "checked_source"
    compared_tools = "compared_tools"
    asked_teacher = "asked_teacher"
    asked_peer = "asked_peer"
    tested_prompts = "tested_prompts"
    none = "none"


class ClassificationStatus(str, Enum):
    classified = "classified"
    abstained = "abstained"
    rejected_pii = "rejected_pii"


class AbstainReason(str, Enum):
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    LOW_MARGIN = "LOW_MARGIN"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    CONFLICTING_SIGNALS = "CONFLICTING_SIGNALS"
    PII_DETECTED = "PII_DETECTED"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"


class Flag(str, Enum):
    BLIND_ACCEPTANCE = "BLIND_ACCEPTANCE"
    OVERCONFIDENT_REJECT = "OVERCONFIDENT_REJECT"
    AMBIGUOUS_MULTI_DOMAIN = "AMBIGUOUS_MULTI_DOMAIN"


# --------------------------------------------------------------------------- input
class DecisionLog(BaseModel):
    """One anonymised pupil decision about one AI output. Holds no identity by design."""

    model_config = ConfigDict(extra="forbid", use_enum_values=True, str_strip_whitespace=False)

    log_id: str = Field(min_length=8, max_length=64, description="random UUID4 assigned at export")
    class_code: str
    grade_band: Literal["5-6", "7-8", "9-10", "11-13"]
    subject: Subject
    task_type: TaskType
    ai_tool_type: ToolType
    ai_output_excerpt: str = Field(max_length=300)
    decision: Literal["accept", "change", "reject"]
    reason: str = Field(default="", max_length=500)
    self_confidence: int = Field(ge=1, le=5)
    decision_time_bucket: Literal["<10s", "10-60s", "1-5min", ">5min"]
    edit_ratio: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    verification_actions: list[VerificationAction] = Field(default_factory=list)
    iso_week: str
    lang: Literal["de", "en"]

    @field_validator("class_code")
    @classmethod
    def _class_code(cls, v: str) -> str:
        if not CLASS_CODE_RE.match(v):
            raise ValueError("class_code must match ^[A-Z0-9]{2,6}-\\d{4}$ (e.g. 7B-2027)")
        return v

    @field_validator("iso_week")
    @classmethod
    def _iso_week(cls, v: str) -> str:
        if not ISO_WEEK_RE.match(v):
            raise ValueError("iso_week must look like 2026-W50")
        return v

    @field_validator("log_id")
    @classmethod
    def _log_id(cls, v: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9\-]+", v):
            raise ValueError("log_id must be an opaque id (letters, digits, dashes)")
        return v

    @model_validator(mode="after")
    def _edit_ratio_only_for_change(self) -> "DecisionLog":
        if self.edit_ratio is not None and self.decision != "change":
            raise ValueError("edit_ratio is only allowed when decision == 'change'")
        return self


class LabeledLog(DecisionLog):
    """Synthetic / golden log with gold labels. Used only by scripts and tests, never by the API."""

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    gold_domain: Optional[Domain] = None
    gold_competence: Optional[str] = None
    gold_alt_domains: list[Domain] = Field(default_factory=list)
    edge_case: Optional[Literal["ambiguous", "blind_acceptance", "overconfident_reject", "empty_reason", "off_topic"]] = None
    should_abstain: bool = False
    should_flag: list[Flag] = Field(default_factory=list)
    template_id: Optional[str] = None  # synthetic only: enables a template-grouped dev split

    def to_log(self) -> DecisionLog:
        data = self.model_dump(include=set(DecisionLog.model_fields))
        return DecisionLog.model_validate(data)


# --------------------------------------------------------------------------- output
class Evidence(BaseModel):
    field: Literal["reason", "decision", "verification_actions", "decision_time_bucket", "self_confidence",
                   "ai_tool_type", "task_type", "edit_ratio"]
    span: str
    start: int
    end: int
    cue_id: Optional[str] = None
    weight: float


class Rationale(BaseModel):
    text_de: str
    text_en: str
    evidence: list[Evidence]
    competence_ref: Optional[str]
    generated_by: Literal["template", "llm_validated"] = "template"


class TransparencyLabel(BaseModel):
    label_version: str
    system_name: str
    is_automated: bool
    method_summary: dict[str, str]
    model_version: str
    training_data: dict[str, str]
    inputs_used: list[str]
    inputs_not_used: dict[str, str]
    output_status: str
    confidence_band: Literal["high", "medium", "low", "abstained", "not_applicable"]
    human_oversight: dict[str, str]
    intended_use: dict[str, str]
    prohibited_uses: dict[str, str]
    known_limitations: dict[str, list[str]]
    framework_ref: dict[str, str]
    regulatory_notes: dict[str, list[str]]
    generated_at: str


class ClassificationResult(BaseModel):
    log_id: str
    status: ClassificationStatus
    primary_domain: Optional[Domain] = None
    competence_id: Optional[str] = None
    secondary_domain: Optional[Domain] = None
    domain_probs: dict[str, float]
    confidence: float
    margin: float
    abstain_reasons: list[AbstainReason] = Field(default_factory=list)
    flags: list[Flag] = Field(default_factory=list)
    rationale: Rationale
    transparency_label: TransparencyLabel
    model_version: str
    data_hash: str
    thresholds_version: str

    @model_validator(mode="after")
    def _probs_valid(self) -> "ClassificationResult":
        if self.status != ClassificationStatus.rejected_pii:
            if set(self.domain_probs) != set(DOMAIN_CODES):
                raise ValueError("domain_probs must contain exactly ENG, CRE, MAN, SHA")
            total = sum(self.domain_probs.values())
            if abs(total - 1.0) > 1e-6:
                raise ValueError(f"domain_probs must sum to 1 (got {total})")
            if any(p < 0 or p > 1 for p in self.domain_probs.values()):
                raise ValueError("domain_probs must lie in [0,1]")
        if self.status == ClassificationStatus.abstained and not self.abstain_reasons:
            raise ValueError("abstained results need at least one abstain reason")
        return self


class BatchSummary(BaseModel):
    n_total: int
    n_classified: int
    n_abstained: int
    n_rejected_pii: int
    n_invalid: int
    by_domain: dict[str, int]
    flags: dict[str, int]
    invalid_rows: list[dict] = Field(default_factory=list)  # row index + validation error only, never content
