export type Domain = "ENG" | "CRE" | "MAN" | "SHA";
export const DOMAINS: Domain[] = ["ENG", "CRE", "MAN", "SHA"];
export type Lang = "de" | "en";
export type Bi = { de: string; en: string };

/** A k-anonymous count cell: either a value or explicitly suppressed. */
export type CountCell = { n: number; share?: number | null } | { suppressed: true };
export type RateCell = { value: number; n: number } | { suppressed: true };

export const isSuppressed = (c: CountCell | RateCell | undefined): c is { suppressed: true } =>
  !!c && "suppressed" in c && c.suppressed === true;

export interface Health {
  status: string; version: string; model_version: string; model_hash: string; thresholds_version: string;
  llm_provider: string; offline: boolean; logs_loaded: number; k_min_group: number;
}

export interface Competence { id: string; domain: Domain; short_en: string; short_de: string; text_en: string; text_de: string }
export interface DomainInfo { code: Domain; name_en: string; name_de: string }
export interface Framework { meta: { framework: string; source_url: string; accessed: string }; domains: DomainInfo[]; competences: Competence[] }

export interface ClassList { classes: { class_code: string; logs: CountCell }[]; k_min_group: number }

export interface Theme { theme: string; label_de: string; label_en: string; n: number }
export interface DomainAgg {
  count: CountCell;
  decision_mix: Record<"accept" | "change" | "reject", CountCell>;
  competences: Record<string, CountCell>;
  top_themes: Theme[];
}

export interface TransparencyLabel {
  label_version: string; system_name: string; is_automated: boolean; method_summary: Bi; model_version: string;
  training_data: Bi; inputs_used: string[]; inputs_not_used: Bi; output_status: string; confidence_band: string;
  human_oversight: Bi; intended_use: Bi; prohibited_uses: Bi; known_limitations: { de: string[]; en: string[] };
  framework_ref: Record<string, string>; regulatory_notes: { de: string[]; en: string[] }; generated_at: string;
}

export interface ClassSummary {
  class_code: string; week: string | null; k_min_group: number;
  n_logs: CountCell; n_classified: CountCell; n_abstained: CountCell; pii_rejections: CountCell;
  domains: Record<Domain, DomainAgg>;
  competence_strip: ({ competence_id: string; domain: Domain } & ({ n: number; share?: number | null } | { suppressed: true }))[];
  blind_acceptance_rate: RateCell; overconfident_reject_rate: RateCell; abstention_rate: RateCell;
  abstention_by_reason: Record<string, CountCell>;
  verification_mix: Record<string, CountCell>;
  self_confidence_vs_decision: Record<"low" | "mid" | "high", Record<"accept" | "change" | "reject", CountCell>>;
  weeks: string[];
  aggregate_label: TransparencyLabel;
}

export interface Tip {
  id: string; fired: boolean; competence_id: string; domain: Domain; competence_short: Bi; title: Bi; activity: Bi;
  adaptation: Bi; materials: Bi; minutes: number;
  trigger: { metric: string | null; op: string | null; threshold: number | null; value: number | null; n: number };
  why: Bi; data_quality: boolean; severity: number; feedback: { useful: number; not_useful: number };
}

export interface Evidence { field: string; span: string; start: number; end: number; cue_id: string | null; weight: number }
export interface ClassificationResult {
  log_id: string; status: "classified" | "abstained" | "rejected_pii";
  primary_domain: Domain | null; competence_id: string | null; secondary_domain: Domain | null;
  domain_probs: Record<string, number>; confidence: number; margin: number;
  abstain_reasons: string[]; flags: string[];
  rationale: { text_de: string; text_en: string; evidence: Evidence[]; competence_ref: string | null; generated_by: string };
  transparency_label: TransparencyLabel; model_version: string; data_hash: string; thresholds_version: string;
}
export interface BatchSummary {
  n_total: number; n_classified: number; n_abstained: number; n_rejected_pii: number; n_invalid: number;
  by_domain: Record<string, number>; flags: Record<string, number>; invalid_rows: { row: number; errors: { loc: string; type: string }[] }[];
}
export interface ClassifyResponse { results: ClassificationResult[]; summary: BatchSummary; stored: number }

export interface Example {
  kind: string;
  log: { reason: string; decision: string; ai_tool_type: string; task_type: string; verification_actions: string[];
         decision_time_bucket: string; self_confidence: number; edit_ratio: number | null; lang: Lang };
  result: ClassificationResult;
}

export interface RelBin { bin: number; lo: number; hi: number; n: number; confidence: number | null; accuracy: number | null }
export interface RcPoint { coverage: number; selective_accuracy: number; risk: number; threshold: number }
export interface Metrics {
  model_version: string;
  thresholds: { tau: number; delta: number; alpha: number; min_reason_tokens: number; k_min_group: number };
  targets: { selective_accuracy: number; coverage: number; ece: number };
  targets_met: Record<string, boolean>;
  golden: {
    n_logs: number; n_domain_labelled: number; selective_accuracy: number; coverage: number; accuracy_all: number;
    macro_f1_all: number; ece_before_calibration_raw_lr: number; ece_calibrated_lr: number; ece_final_ensemble: number;
    reliability_bins: RelBin[]; reliability_bins_raw_lr: RelBin[]; risk_coverage: RcPoint[];
    abstain_reasons: Record<string, number>; bootstrap_95ci: Record<string, number[] | number>;
    abstention_precision: number; grounding_pass_rate: number;
  };
  pii: { n_attacks: number; n_lookalikes: number; recall: number; false_positive_rate: number };
  synthetic_in_sample: { selective_accuracy: number; coverage: number; risk_coverage: RcPoint[] };
}

export interface ValidationItem { item_id: string; reason: string; decision: string; ai_tool_type: string; task_type: string }
export interface Agreement {
  class_code: string; n_labelled: number; raw_agreement: number | null; kappa: number | null; overrides: number;
  kappa_threshold: number; status: string; recommendation: Bi;
}
