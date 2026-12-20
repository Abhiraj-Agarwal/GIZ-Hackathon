import { useEffect, useState } from "react";
import { CartesianGrid, Legend, ReferenceDot, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { Download, FileText, HelpCircle } from "lucide-react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, useAppState, useDomainName } from "../state";
import { DOMAINS, type ValidationItem } from "../types";
import { ErrorBlock, HBars, Loading, More, PageHeader, SectionTitle, Stat, useLoad } from "../components/ui";
import { TransparencyCard } from "../components/viz";
import { ExampleCard } from "../components/explain";

// One highlighted series (the final system, in the accent); everything it is compared against stays grey.
const C = { main: "#0f5257", ref: "#8d98a8", ideal: "#a3b0bf", grid: "#e3eaf0", axis: "#a3b0bf", tick: "#4a5068", target: "#9a4a07" };
const AXIS = { stroke: C.axis, tick: { fill: C.tick, fontSize: 12, fontFamily: "Urbanist Variable, Urbanist, sans-serif" } };
const legendStyle = { fontSize: 12, color: "#4a5068", paddingBottom: 4 };

function ChartTip({ active, payload, xl, yl, lang }: { active?: boolean; payload?: { payload: { x: number; y: number; n?: number } }[]; xl: string; yl: string; lang: "de" | "en" }) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  return (
    <div className="rounded-sm bg-ink-900 px-3 py-2 text-xs leading-relaxed text-ground shadow-lg">
      <div>{xl}: <strong className="num font-semibold text-white">{pct(p.x, lang, 1)}</strong></div>
      <div>{yl}: <strong className="num font-semibold text-white">{pct(p.y, lang, 1)}</strong></div>
      {p.n != null && <div>n = <span className="num">{p.n}</span></div>}
    </div>
  );
}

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
      if (i >= items.length || (e.target as HTMLElement)?.tagName === "SELECT") return;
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
  const { classCode, week, version } = useAppState();
  const m = useLoad(() => api.metrics(), []);
  const s = useLoad(() => (classCode ? api.summary(classCode, week) : Promise.resolve(null)), [classCode, week, version]);
  const [tick, setTick] = useState(0);
  const ag = useLoad(() => (classCode ? api.agreement(classCode) : Promise.resolve(null)), [classCode, tick]);
  const label = useLoad(() => api.systemLabel(), [version]);
  const ex = useLoad(() => api.example("classified"), [version]);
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

  return (
    <>
      <PageHeader title={t("dec.title")} lead={g ? t("dec.lead", { n: g.n_logs }) : undefined} />
      {m.loading && <Loading />}
      {m.error && <ErrorBlock error={m.error} onRetry={m.retry} />}
      {mm && g && (
        <div className="section-rule">
          <section aria-label={t("unc.headline")} className="flex flex-wrap gap-x-14 gap-y-6">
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
          </section>

          <section aria-labelledby="cr">
            <SectionTitle id="cr">{t("dec.reasons", { c: classCode ?? "…" })}</SectionTitle>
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

          <div className="!border-t-0 !pt-0">
            <More label={t("dec.charts")}>
              <div className="grid gap-10 lg:grid-cols-2">
                <section aria-labelledby="rel">
                  <SectionTitle id="rel" hint={t("unc.reliabilityHint", { n: g.n_domain_labelled })}>{t("unc.reliability")}</SectionTitle>
                  <div className="h-72">
                    <ResponsiveContainer>
                      <ScatterChart margin={{ top: 8, right: 12, bottom: 24, left: 0 }}>
                        <CartesianGrid stroke={C.grid} />
                        <XAxis type="number" dataKey="x" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} label={{ value: t("unc.confidence"), position: "insideBottom", offset: -14, fill: C.tick, fontSize: 12 }} />
                        <YAxis type="number" dataKey="y" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} width={48} />
                        <Tooltip content={<ChartTip xl={t("unc.confidence")} yl={t("unc.accuracy")} lang={lang} />} cursor={{ strokeDasharray: "3 3", stroke: C.axis }} />
                        <Legend verticalAlign="top" align="left" height={30} iconSize={10} wrapperStyle={legendStyle} formatter={(v) => <span style={{ color: C.tick }}>{v}</span>} />
                        <Scatter name={t("unc.perfect")} data={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} line={{ stroke: C.ideal, strokeDasharray: "4 4", strokeWidth: 1.5 }} shape={() => <g />} legendType="plainline" isAnimationActive={false} />
                        <Scatter name={t("unc.raw")} data={g.reliability_bins_raw_lr.filter((b) => b.n).map((b) => ({ x: b.confidence, y: b.accuracy, n: b.n }))} fill={C.ref} line={{ stroke: C.ref, strokeWidth: 2 }} isAnimationActive={false} />
                        <Scatter name={t("unc.ensemble")} data={g.reliability_bins.filter((b) => b.n).map((b) => ({ x: b.confidence, y: b.accuracy, n: b.n }))} fill={C.main} line={{ stroke: C.main, strokeWidth: 2 }} isAnimationActive={false} />
                      </ScatterChart>
                    </ResponsiveContainer>
                  </div>
                </section>
                <section aria-labelledby="rc">
                  <SectionTitle id="rc" hint={t("unc.riskcovHint")}>{t("unc.riskcov")}</SectionTitle>
                  <div className="h-72">
                    <ResponsiveContainer>
                      <ScatterChart margin={{ top: 8, right: 12, bottom: 24, left: 0 }}>
                        <CartesianGrid stroke={C.grid} />
                        <XAxis type="number" dataKey="x" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} label={{ value: t("unc.coverage"), position: "insideBottom", offset: -14, fill: C.tick, fontSize: 12 }} />
                        <YAxis type="number" dataKey="y" domain={[0.5, 1]} ticks={[0.5, 0.6, 0.7, 0.8, 0.9, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} width={48} />
                        <Tooltip content={<ChartTip xl={t("unc.coverage")} yl={t("unc.selacc")} lang={lang} />} cursor={{ strokeDasharray: "3 3", stroke: C.axis }} />
                        <Legend verticalAlign="top" align="left" height={30} iconSize={10} wrapperStyle={legendStyle} formatter={(v) => <span style={{ color: C.tick }}>{v}</span>} />
                        <ReferenceLine y={mm.targets.selective_accuracy} stroke={C.target} strokeDasharray="3 3" />
                        <ReferenceLine x={mm.targets.coverage} stroke={C.target} strokeDasharray="3 3" />
                        <Scatter name={t("unc.synthetic")} data={mm.synthetic_in_sample.risk_coverage.map((p) => ({ x: p.coverage, y: p.selective_accuracy }))} fill={C.ref} line={{ stroke: C.ref, strokeWidth: 2 }} shape={() => <g />} legendType="plainline" isAnimationActive={false} />
                        <Scatter name={t("unc.golden")} data={g.risk_coverage.map((p) => ({ x: p.coverage, y: p.selective_accuracy }))} fill={C.main} line={{ stroke: C.main, strokeWidth: 2 }} shape={() => <g />} legendType="plainline" isAnimationActive={false} />
                        <ReferenceDot x={g.coverage} y={g.selective_accuracy} r={6} fill={C.main} stroke="#fff" strokeWidth={2} />
                      </ScatterChart>
                    </ResponsiveContainer>
                  </div>
                </section>
              </div>
            </More>
            <More label={t("dec.example")}>
              <p className="mb-5 max-w-[64ch] text-sm text-ink-500">{t("tr.exampleHint")}</p>
              {ex.loading && <Loading />}
              {ex.error && <ErrorBlock error={ex.error} onRetry={ex.retry} />}
              {ex.data && <div className="max-w-[720px]"><ExampleCard ex={ex.data} tau={mm.thresholds.tau} /></div>}
            </More>
            <More label={t("dec.label")}>
              <div className="mb-5 flex flex-wrap gap-2">
                <button onClick={download} disabled={!label.data} className="btn btn-secondary btn-sm"><Download className="h-4 w-4" aria-hidden /> {t("tr.json")}</button>
                <a href={api.systemLabelMarkdownUrl(lang)} download={`transparency_label_${lang}.md`} className="btn btn-secondary btn-sm"><FileText className="h-4 w-4" aria-hidden /> {t("tr.md")}</a>
              </div>
              {label.loading && <Loading />}
              {label.error && <ErrorBlock error={label.error} onRetry={label.retry} />}
              {label.data && <TransparencyCard label={label.data} />}
            </More>
          </div>
        </div>
      )}
    </>
  );
}
