import { lazy, Suspense, useEffect, useState } from "react";
import { Download, FileText, HelpCircle } from "lucide-react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, useAppState, useDomainName } from "../state";
import { DOMAINS, type ValidationItem } from "../types";
import { ErrorBlock, HBars, Loading, More, PageHeader, SectionTitle, Stat, useLoad } from "../components/ui";
import { TransparencyCard, weekLabel } from "../components/viz";
import { DecisionExplorer, Pipeline } from "../components/explain";

// Recharts is heavy and the charts sit behind "More": load them only when that disclosure first opens.
const CalibrationCharts = lazy(() => import("../components/CalibrationCharts"));

function Target({ met, text }: { met: boolean; text: string }) {
  return <span className={`text-[13px] ${met ? "text-accent" : "text-warn"}`}>{text}</span>;
}

/** The labelling queue: one pupil reason at a time, keys 1–4 (5 = unclear). */
function Queue({ items, onDone }: { items: ValidationItem[]; onDone: () => void }) {
  const { t, lang } = useI18n();
  const dn = useDomainName();
  const [i, setI] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<Error | null>(null);
  const label = async (value: string) => {
    if (busy || i >= items.length) return;
    setBusy(true);
    try { await api.label(items[i].item_id, { label: value }); setI((x) => x + 1); onDone(); }
    catch (e) { setErr(e as Error); }
    setBusy(false);
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      // Keys 1–5 label only while the queue is live: never while typing in a field or with a dialog open.
      const el = e.target as HTMLElement | null;
      if (i >= items.length || e.ctrlKey || e.metaKey || e.altKey) return;
      if (el && (["SELECT", "INPUT", "TEXTAREA"].includes(el.tagName) || el.isContentEditable)) return;
      if (document.getElementById("root")?.hasAttribute("inert")) return;
      const map: Record<string, string> = { "1": "ENG", "2": "CRE", "3": "MAN", "4": "SHA", "5": "unclear" };
      if (map[e.key]) label(map[e.key]);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  const cur = i < items.length ? items[i] : null;
  if (!cur) return <p className="mt-6 text-ink-500">{t("val.done")}</p>;
  const choice = "btn btn-secondary justify-start gap-2.5 px-3.5 text-left";
  return (
    <div className="mt-6 max-w-[720px]" aria-live="polite">
      {err && <div className="mb-4"><ErrorBlock error={err} /></div>}
      <div className="mb-5 flex items-center gap-4">
        <div className="flex flex-1 gap-1" aria-hidden>
          {items.map((_, k) => <span key={k} className={`h-1 flex-1 rounded-full ${k < i ? "bg-accent" : k === i ? "bg-ink-300" : "bg-ink-100"}`} />)}
        </div>
        <span className="num text-sm text-ink-500">{t("val.progress", { i: i + 1, n: items.length })}</span>
      </div>
      <blockquote key={cur.item_id} className="border-l-2 border-ink-900 pl-5 text-[21px] leading-snug tracking-[-0.01em] text-ink-900">
        {cur.reason ? cur.reason : <span className="text-base italic text-ink-500">{t("val.empty")}</span>}
      </blockquote>
      <p className="mt-2 text-sm text-ink-500">{t("val.context", { d: t(`decision.${cur.decision}`), tool: cur.ai_tool_type, task: cur.task_type })}</p>
      <fieldset className="mt-6">
        <legend className="mb-3 font-semibold text-ink-900">{t("val.pick")}</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {DOMAINS.map((d, k) => (
            <button key={d} onClick={() => label(d)} disabled={busy} className={choice}>
              <span className="h-2.5 w-2.5 shrink-0 rounded-[3px]" style={{ background: DOMAIN_COLOR[d] }} aria-hidden />
              <span className="flex-1 truncate font-medium">{dn(d, lang)}</span>
              <kbd className="font-mono text-xs font-normal text-ink-500">{k + 1}</kbd>
            </button>
          ))}
          <button onClick={() => label("unclear")} disabled={busy} className={choice}>
            <HelpCircle className="h-4 w-4 shrink-0 text-ink-500" aria-hidden /><span className="flex-1 font-medium">{t("val.unclear")}</span>
            <kbd className="font-mono text-xs font-normal text-ink-500">5</kbd>
          </button>
        </div>
      </fieldset>
    </div>
  );
}

export default function Decides() {
  const { t, lang, pick } = useI18n();
  const { classCode, week, version, health } = useAppState();
  const m = useLoad(() => api.metrics(), []);
  const s = useLoad(() => (classCode ? api.summary(classCode, week) : Promise.resolve(null)), [classCode, week, version]);
  const [tick, setTick] = useState(0);
  const ag = useLoad(() => (classCode ? api.agreement(classCode) : Promise.resolve(null)), [classCode, tick]);
  const label = useLoad(() => api.systemLabel(), [version]);
  const [items, setItems] = useState<ValidationItem[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<Error | null>(null);
  useEffect(() => { setItems(null); }, [classCode]);

  const start = async () => {
    if (!classCode) return;
    setBusy(true); setErr(null);
    try { setItems((await api.sample(classCode, 10)).items); } catch (e) { setErr(e as Error); }
    setBusy(false);
  };
  const download = () => {
    if (!label.data) return;
    const blob = new Blob([JSON.stringify(label.data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "transparency_label.json";
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const mm = m.data;
  const g = mm?.golden;
  const a = ag.data;
  const reasons = s.data ? Object.entries(s.data.abstention_by_reason)
    .map(([key, cell]) => ({ key, label: t(`reason.${key}`), cell }))
    .sort((x, y) => ("n" in y.cell ? y.cell.n : -1) - ("n" in x.cell ? x.cell.n : -1)) : [];
  const scope = week ? weekLabel(week, lang) : t("common.allWeeks");

  return (
    <>
      <PageHeader title={t("dec.title")} lead={t("dec.lead2")} />
      {m.loading && <Loading h="h-64" />}
      {m.error && <ErrorBlock error={m.error} onRetry={m.retry} />}
      {mm && g && (
        <div className="section-rule">
          <section aria-labelledby="pipe">
            <SectionTitle id="pipe">{t("pipe.title")}</SectionTitle>
            <Pipeline tau={mm.thresholds.tau} delta={mm.thresholds.delta} llm={health?.llm_provider ?? null} />
          </section>

          <section aria-labelledby="ex">
            <SectionTitle id="ex">{t("ex.title")}</SectionTitle>
            <DecisionExplorer tau={mm.thresholds.tau} />
          </section>

          <section aria-labelledby="test">
            <SectionTitle id="test" hint={t("dec.testedHint")}>{t("dec.tested", { n: g.n_logs })}</SectionTitle>
            <div className="flex flex-wrap gap-x-14 gap-y-6">
              <Stat label={t("dec.sel")} foot={<Target met={mm.targets_met.selective_accuracy_at_configured_thresholds}
                text={t(mm.targets_met.selective_accuracy_at_configured_thresholds ? "dec.met" : "dec.missed", { t: `≥ ${pct(mm.targets.selective_accuracy, lang)}` })} />}>
                {pct(g.selective_accuracy, lang, 1)}
              </Stat>
              <Stat label={t("dec.cov")} foot={<Target met={mm.targets_met.coverage_at_configured_thresholds}
                text={t(mm.targets_met.coverage_at_configured_thresholds ? "dec.met" : "dec.missed", { t: `≥ ${pct(mm.targets.coverage, lang)}` })} />}>
                {pct(g.coverage, lang, 1)}
              </Stat>
              <Stat label={t("dec.ece")} foot={<Target met={mm.targets_met.ece_final_ensemble}
                text={t(mm.targets_met.ece_final_ensemble ? "dec.met" : "dec.missed", { t: `≤ ${mm.targets.ece}` })} />}>
                {g.ece_final_ensemble.toFixed(3)}
              </Stat>
            </div>
          </section>

          <section aria-labelledby="cr">
            <SectionTitle id="cr" hint={t("dec.scope", { w: scope })}>{t("dec.reasons", { c: classCode ?? "…" })}</SectionTitle>
            {s.loading && !s.data && <Loading />}
            {s.error && <ErrorBlock error={s.error} onRetry={s.retry} />}
            {s.data && <div className="max-w-[640px]"><HBars labelW="12rem" rows={reasons} /></div>}
          </section>

          <section aria-labelledby="chk">
            <SectionTitle id="chk">{t("dec.check")}</SectionTitle>
            <p className="max-w-[64ch] text-[15px] leading-relaxed text-ink-500">
              {t("dec.checkLead")}{" "}
              {a && a.kappa != null && <span className="text-ink-900">{t("dec.soFar", { k: a.kappa.toFixed(2), n: a.n_labelled })}</span>}
            </p>
            {a && a.kappa != null && <p className="mt-2 max-w-[64ch] text-sm text-ink-500">{pick(a.recommendation)}</p>}
            {err && <div className="mt-4"><ErrorBlock error={err} /></div>}
            {!items && <button onClick={start} disabled={busy || !classCode} className="btn btn-primary mt-5">{t("dec.start")}</button>}
            {items && <Queue items={items} onDone={() => setTick((x) => x + 1)} />}
          </section>

          <section aria-labelledby="lbl">
            <SectionTitle id="lbl" hint={t("dec.labelHint")} action={
              <div className="flex flex-wrap gap-2">
                <button onClick={download} disabled={!label.data} className="btn btn-secondary btn-sm"><Download className="h-4 w-4" aria-hidden /> {t("tr.json")}</button>
                <a href={api.systemLabelMarkdownUrl(lang)} download={`transparency_label_${lang}.md`} className="btn btn-secondary btn-sm"><FileText className="h-4 w-4" aria-hidden /> {t("tr.md")}</a>
              </div>}>
              {t("dec.label")}
            </SectionTitle>
            {label.loading && <Loading />}
            {label.error && <ErrorBlock error={label.error} onRetry={label.retry} />}
            {label.data && <div className="max-w-[760px]"><TransparencyCard label={label.data} compact /></div>}
          </section>

          <div className="!border-t-0 !pt-0">
            {label.data && (
              <More label={t("dec.labelFull")}>
                <div className="max-w-[760px]"><TransparencyCard label={label.data} /></div>
              </More>
            )}
            <More label={t("dec.charts")}>
              <Suspense fallback={<Loading h="h-72" />}><CalibrationCharts mm={mm} /></Suspense>
            </More>
          </div>
        </div>
      )}
    </>
  );
}
