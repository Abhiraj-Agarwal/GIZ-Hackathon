import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, DOMAIN_TINT, useDomainName } from "../state";
import { DOMAINS, type Domain, type Example } from "../types";

/** Reason text with evidence spans highlighted at their exact offsets. */
export function EvidenceText({ text, spans, domain }: { text: string; spans: { start: number; end: number; weight: number }[]; domain?: Domain | null }) {
  const sorted = [...spans].sort((a, b) => a.start - b.start || b.end - a.end);
  const parts: React.ReactNode[] = [];
  let pos = 0;
  sorted.forEach((s, i) => {
    if (s.start < pos) return;
    if (s.start > pos) parts.push(text.slice(pos, s.start));
    parts.push(
      <mark key={i} className="rounded-[3px] px-0.5 text-ink-900" style={{ background: domain ? DOMAIN_TINT[domain] : "#fdf1d6", boxShadow: `inset 0 -2px 0 ${domain ? DOMAIN_COLOR[domain] : "#b9790a"}` }}>
        {text.slice(s.start, s.end)}
      </mark>,
    );
    pos = s.end;
  });
  if (pos < text.length) parts.push(text.slice(pos));
  return <p className="text-[19px] leading-relaxed tracking-[-0.005em] text-ink-900">{parts.length ? parts : <span className="italic text-ink-500">∅</span>}</p>;
}

export function ProbBars({ probs, tau }: { probs: Record<string, number>; tau?: number }) {
  const { lang } = useI18n();
  const dn = useDomainName();
  return (
    <ul className="space-y-2">
      {DOMAINS.map((d) => (
        <li key={d} className="grid grid-cols-[9.5rem_1fr_3.25rem] items-center gap-3 text-sm">
          <span className="flex items-center gap-1.5 text-ink-700"><span className="h-2 w-2 rounded-[2px]" style={{ background: DOMAIN_COLOR[d] }} aria-hidden />{dn(d, lang)}</span>
          <span className="relative h-2.5 rounded-[4px] bg-ink-100">
            <span className="block h-2.5 rounded-[4px]" style={{ width: `${(probs[d] ?? 0) * 100}%`, background: DOMAIN_COLOR[d] }} />
            {tau != null && <span className="absolute top-[-4px] h-[18px] w-[2px] rounded-full bg-ink-900" style={{ left: `${tau * 100}%` }} title={`τ = ${tau}`} />}
          </span>
          <span className="num text-right font-semibold text-ink-900">{pct(probs[d] ?? 0, lang)}</span>
        </li>
      ))}
    </ul>
  );
}

export function ExampleCard({ ex, tau }: { ex: Example; tau?: number }) {
  const { t, lang } = useI18n();
  const r = ex.result;
  const reasonSpans = r.rationale.evidence.filter((e) => e.field === "reason");
  const domain = r.primary_domain;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-1.5">
        <span className={`chip ${r.status === "classified" ? "bg-accent text-white" : "border border-ink-900 bg-transparent"}`}>{t(`st.${r.status}`)}</span>
        <span className="chip">{t(`decision.${ex.log.decision}`)}</span>
        <span className="chip">{ex.log.ai_tool_type} · {ex.log.task_type}</span>
        {ex.log.verification_actions.filter((v) => v !== "none").map((v) => <span key={v} className="chip">{t(`verif.${v}`)}</span>)}
        {r.abstain_reasons.map((a) => <span key={a} className="chip border border-[#e2b25c] bg-[#fdf3dc] text-[#5a3a05]">{t(`reason.${a}`)}</span>)}
        {r.flags.map((f) => <span key={f} className="chip border border-ink-300 bg-transparent">{t(`flag.${f}`)}</span>)}
      </div>
      <blockquote className="border-l-2 border-ink-900 pl-5">
        <EvidenceText text={ex.log.reason} spans={reasonSpans} domain={domain ?? r.secondary_domain} />
      </blockquote>
      <div>
        <h4 className="mb-2.5 text-sm font-semibold text-ink-700">{t("tr.probs")}</h4>
        <ProbBars probs={r.domain_probs} tau={tau} />
      </div>
      <div className="rounded-sm bg-ground-2/60 px-4 py-3.5 text-[15px] leading-relaxed text-ink-900">
        <p>{lang === "de" ? r.rationale.text_de : r.rationale.text_en}</p>
        <p className="mt-2 text-xs text-ink-500">{t("tr.by", { g: r.rationale.generated_by })} · <span className="font-mono">{r.thresholds_version}</span></p>
      </div>
    </div>
  );
}
