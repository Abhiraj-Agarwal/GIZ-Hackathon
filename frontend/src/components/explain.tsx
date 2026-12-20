import { useEffect, useState } from "react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { Empty, Loading } from "./ui";
import { ACCENT, MARKER, useDomainName } from "../state";
import { DOMAINS, type Example } from "../types";

/** Reason text with evidence spans highlighted at their exact offsets. */
export function EvidenceText({ text, spans }: { text: string; spans: { start: number; end: number; weight: number }[] }) {
  const sorted = [...spans].sort((a, b) => a.start - b.start || b.end - a.end);
  const parts: React.ReactNode[] = [];
  let pos = 0;
  sorted.forEach((s, i) => {
    if (s.start < pos) return;
    if (s.start > pos) parts.push(text.slice(pos, s.start));
    parts.push(
      <mark key={i} className="rounded-[3px] px-0.5 text-ink-900" style={{ background: MARKER.bg, boxShadow: `inset 0 -2px 0 ${MARKER.line}` }}>
        {text.slice(s.start, s.end)}
      </mark>,
    );
    pos = s.end;
  });
  if (pos < text.length) parts.push(text.slice(pos));
  return <p className="text-[20px] leading-relaxed tracking-[-0.005em] text-ink-900">{parts.length ? parts : <span className="italic text-ink-500">∅</span>}</p>;
}

/** Domain probabilities: grey bars, the top domain in the accent, and a line at τ (the bar it must cross). */
export function ProbBars({ probs, tau }: { probs: Record<string, number>; tau?: number }) {
  const { lang } = useI18n();
  const dn = useDomainName();
  const top = DOMAINS.reduce((a, b) => ((probs[b] ?? 0) > (probs[a] ?? 0) ? b : a));
  return (
    <ul className="space-y-2">
      {DOMAINS.map((d) => (
        <li key={d} className="grid grid-cols-[9.5rem_1fr_3.25rem] items-center gap-3 text-sm">
          <span className={d === top ? "font-semibold text-ink-900" : "text-ink-700"}>{dn(d, lang)}</span>
          <span className="relative h-2.5 rounded-[4px] bg-ink-100">
            <span className="block h-2.5 rounded-[4px]" style={{ width: `${(probs[d] ?? 0) * 100}%`, background: d === top ? ACCENT : "#a9aeb7" }} />
            {tau != null && <span className="absolute top-[-4px] h-[18px] w-[2px] rounded-full bg-ink-900" style={{ left: `${tau * 100}%` }} title={`τ = ${tau}`} />}
          </span>
          <span className="num text-right font-semibold text-ink-900">{pct(probs[d] ?? 0, lang)}</span>
        </li>
      ))}
    </ul>
  );
}

/** The decision path of one log, as four numbered steps. τ and δ come from /api/metrics, never from the UI. */
export function Pipeline({ tau, delta, llm }: { tau: number; delta: number; llm: string | null }) {
  const { t, lang } = useI18n();
  const steps = [1, 2, 3, 4].map((n) => ({
    n, title: t(`pipe.${n}.t`),
    text: t(`pipe.${n}.d`, { tau: pct(tau, lang), delta: t("pipe.points", { n: Math.round(delta * 100) }) }),
  }));
  return (
    <div>
      <ol className="grid gap-x-8 gap-y-6 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s) => (
          <li key={s.n} className="border-t-2 border-ink-900 pt-3">
            <span className="num font-mono text-xs text-ink-500">0{s.n}</span>
            <h3 className="mt-1 font-semibold text-ink-900">{s.title}</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-ink-500">{s.text}</p>
          </li>
        ))}
      </ol>
      <p className="mt-6 max-w-[72ch] text-sm text-ink-500">
        {llm && llm !== "none" ? t("pipe.llmOn", { p: llm }) : t("pipe.llmOff")}
      </p>
    </div>
  );
}

// Order of the switch. "ambiguous" comes before the general "abstained" so that, when both are the same log,
// the more specific name is the one shown.
const KINDS = ["classified", "ambiguous", "abstained", "blind"] as const;
type Kind = (typeof KINDS)[number];

/** Segmented switch over the example kinds that have a real case in the data; nothing is substituted. */
export function DecisionExplorer({ tau }: { tau: number }) {
  const { t } = useI18n();
  const [cases, setCases] = useState<Partial<Record<Kind, Example>> | null>(null);
  const [kind, setKind] = useState<Kind>("classified");
  useEffect(() => {
    let alive = true;
    Promise.allSettled(KINDS.map((k) => api.exampleIfAny(k))).then((rs) => {
      if (!alive) return;
      const found: Partial<Record<Kind, Example>> = {};
      const seen = new Set<string>();
      rs.forEach((r, i) => {
        if (r.status !== "fulfilled" || !r.value || seen.has(r.value.result.log_id)) return; // one log, one case
        seen.add(r.value.result.log_id);
        found[KINDS[i]] = r.value;
      });
      setCases(found);
    });
    return () => { alive = false; };
  }, []);
  if (!cases) return <Loading h="h-80" />;
  const kinds = KINDS.filter((k) => cases[k]);
  if (!kinds.length) return <Empty>{t("ex.none")}</Empty>;
  const cur = cases[kind] ? kind : kinds[0];
  return (
    <div>
      <fieldset>
        <legend className="sr-only">{t("ex.pick")}</legend>
        <div className="inline-flex max-w-full flex-wrap gap-1 rounded-md bg-ink-100 p-1">
          {kinds.map((k) => (
            <label key={k} className="relative">
              <input type="radio" name="example-kind" value={k} checked={cur === k} onChange={() => setKind(k)} className="peer sr-only" />
              <span className="flex min-h-[40px] cursor-pointer items-center rounded-sm px-3.5 text-[16px] text-ink-500 transition-colors duration-150 hover:text-ink-900 peer-checked:bg-paper peer-checked:font-semibold peer-checked:text-ink-900 peer-checked:shadow-sm peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-accent">
                {t(`ex.kind.${k}`)}
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <div className="mt-7 max-w-[760px]" aria-live="polite">
        <ExampleCard key={cur} ex={cases[cur]!} kind={cur} tau={tau} />
      </div>
    </div>
  );
}

const codeText = (v: string) => v.replace(/_/g, " ");

export function ExampleCard({ ex, tau, kind }: { ex: Example; tau?: number; kind?: string }) {
  const { t, lang } = useI18n();
  const dn = useDomainName();
  const r = ex.result;
  const reasonSpans = r.rationale.evidence.filter((e) => e.field === "reason");
  const domain = r.primary_domain;
  const checks = ex.log.verification_actions.filter((v) => v !== "none");
  const fields: [string, React.ReactNode][] = [
    [t("ex.decision"), t(`decision.${ex.log.decision}`)],
    [t("ex.tool"), codeText(ex.log.ai_tool_type)],
    [t("ex.task"), codeText(ex.log.task_type)],
    [t("ex.checks"), checks.length ? checks.map((v) => t(`verif.${v}`)).join(", ") : t("verif.none")],
    [t("ex.time"), <span key="time" className="num">{ex.log.decision_time_bucket}</span>],
    [t("ex.conf"), <span key="conf" className="num">{ex.log.self_confidence} / 5</span>],
  ];
  const because = [...r.abstain_reasons.map((a) => t(`reason.${a}`)), ...r.flags.map((f) => t(`flag.${f}`))];
  return (
    <div className="space-y-7">
      {kind && <p className="max-w-[64ch] text-[16px] leading-relaxed text-ink-700">{t(`ex.why.${kind}`)}</p>}

      <section>
        <h3 className="mb-2.5 text-sm font-semibold text-ink-700">{t("ex.log")}</h3>
        <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-3">
          {fields.map(([k, v]) => (
            <div key={k}><dt className="text-ink-500">{k}</dt><dd className="mt-0.5 text-ink-900">{v}</dd></div>
          ))}
        </dl>
        <blockquote className="mt-5 border-l-2 border-ink-900 pl-5" aria-label={t("ex.reason")}>
          <EvidenceText text={ex.log.reason} spans={reasonSpans} />
        </blockquote>
        {reasonSpans.length > 0 && <p className="mt-2 text-xs text-ink-500">{t("tr.exampleHint")}</p>}
      </section>

      <section>
        <h3 className="mb-2.5 text-sm font-semibold text-ink-700">{t("ex.outcome")}</h3>
        <p className="text-[18px] text-ink-900">
          {r.status === "classified" && domain
            ? <span className="inline-flex items-center gap-2 font-semibold">{t("ex.sorted", { d: dn(domain, lang) })}{r.competence_id && <span className="font-mono text-[14px] font-normal text-ink-500">{r.competence_id}</span>}</span>
            : <span className="font-semibold">{t("ex.left")}</span>}
          {r.status !== "classified" && domain && r.secondary_domain && (
            <span className="text-ink-700"> · {t("ex.candidates", { a: dn(domain, lang), b: dn(r.secondary_domain, lang) })}</span>
          )}
          <span className="text-ink-500"> · {t("ex.confidence", { p: pct(r.confidence, lang) })}</span>
        </p>
        {because.length > 0 && (
          <p className="mt-1.5 text-sm text-ink-700">{t("ex.because")}: {because.join(" · ")}</p>
        )}
        <div className="mt-5">
          <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-[0.06em] text-ink-500">{t("tr.probs")}</h4>
          <ProbBars probs={r.domain_probs} tau={tau} />
        </div>
      </section>

      <section className="border-l-2 border-accent pl-5">
        <h3 className="mb-1.5 text-sm font-semibold text-ink-700">{t("ex.rationale")}</h3>
        <p className="text-[16px] leading-relaxed text-ink-900">{lang === "de" ? r.rationale.text_de : r.rationale.text_en}</p>
        <p className="mt-2 text-xs text-ink-500">{t("tr.by", { g: r.rationale.generated_by })} · <span className="font-mono">{r.thresholds_version}</span></p>
      </section>
    </div>
  );
}
