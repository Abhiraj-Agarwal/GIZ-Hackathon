import { CartesianGrid, Legend, ReferenceDot, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { AlertCircle, CheckCircle2 } from "lucide-react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { useAppState } from "../state";
import { ErrorBlock, HBars, Loading, PageHeader, SectionTitle, Stat, useLoad } from "../components/ui";
import { ExampleCard } from "../components/explain";

// One highlighted series (the final system, in the site's accent); everything it is compared against stays grey.
const C = { main: "#0f5257", ref: "#8d98a8", ideal: "#a3b0bf", grid: "#e3eaf0", axis: "#a3b0bf", tick: "#4a5068", target: "#9a4a07" };
const AXIS = { stroke: C.axis, tick: { fill: C.tick, fontSize: 12, fontFamily: "Urbanist Variable, Urbanist, sans-serif" } };

function Tile({ label, value, target, met }: { label: string; value: string; target: string; met: boolean }) {
  const { t } = useI18n();
  return (
    <Stat label={label} foot={
      <span className={`inline-flex items-center gap-1 text-xs font-medium ${met ? "text-ok" : "text-warn"}`}>
        {met ? <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> : <AlertCircle className="h-3.5 w-3.5" aria-hidden />}
        {met ? t("unc.metric.target", { t: target }) : t("unc.metric.missed", { t: target })}
      </span>}>
      {value}
    </Stat>
  );
}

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

const legendStyle = { fontSize: 12, color: "#2e3343", paddingBottom: 4 };

export default function Uncertainty() {
  const { t, lang } = useI18n();
  const { classCode, week, version } = useAppState();
  const m = useLoad(() => api.metrics(), []);
  const s = useLoad(() => (classCode ? api.summary(classCode, week) : Promise.resolve(null)), [classCode, week, version]);
  const ex = useLoad(() => api.example("ambiguous").catch(() => api.example("abstained")), [version]);

  const mm = m.data;
  const g = mm?.golden;
  return (
    <>
      <PageHeader title={t("unc.title")} lead={t("unc.lead")} />
      {m.loading && <Loading />}
      {m.error && <ErrorBlock error={m.error} onRetry={m.retry} />}
      {mm && g && (
        <div className="space-y-10">
          <section aria-labelledby="head" className="grid gap-8 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] lg:items-start">
            <div>
              <SectionTitle id="head">{t("unc.headline")}</SectionTitle>
              <div className="panel grid gap-px overflow-hidden bg-[color:var(--rule)] sm:grid-cols-3">
                <Tile label={t("unc.metric.sel")} value={pct(g.selective_accuracy, lang, 1)} target={`≥ ${pct(mm.targets.selective_accuracy, lang)}`} met={mm.targets_met.selective_accuracy_at_configured_thresholds} />
                <Tile label={t("unc.metric.cov")} value={pct(g.coverage, lang, 1)} target={`≥ ${pct(mm.targets.coverage, lang)}`} met={mm.targets_met.coverage_at_configured_thresholds} />
                <Tile label={t("unc.metric.ece")} value={g.ece_final_ensemble.toFixed(3)} target={`≤ ${mm.targets.ece}`} met={mm.targets_met.ece_final_ensemble} />
              </div>
            </div>
            <div className="max-w-prose space-y-3 text-[15px] leading-relaxed text-ink-700 lg:pt-12">
              <p>{t("unc.explain1", { tau: mm.thresholds.tau, delta: mm.thresholds.delta })}</p>
              <p>{t("unc.explain2", { cov: pct(g.coverage, lang), acc: pct(g.selective_accuracy, lang) })}</p>
              <p>{t("unc.explain3")}</p>
            </div>
          </section>

          <div className="grid gap-4 lg:grid-cols-2">
            <section className="panel p-6" aria-labelledby="rel">
              <SectionTitle id="rel" hint={t("unc.reliabilityHint", { n: g.n_domain_labelled })}>{t("unc.reliability")}</SectionTitle>
              <div className="h-72">
                <ResponsiveContainer>
                  <ScatterChart margin={{ top: 8, right: 12, bottom: 24, left: 0 }}>
                    <CartesianGrid stroke={C.grid} />
                    <XAxis type="number" dataKey="x" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} label={{ value: t("unc.confidence"), position: "insideBottom", offset: -14, fill: C.tick, fontSize: 12 }} />
                    <YAxis type="number" dataKey="y" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} width={48} />
                    <Tooltip content={<ChartTip xl={t("unc.confidence")} yl={t("unc.accuracy")} lang={lang} />} cursor={{ strokeDasharray: "3 3", stroke: C.axis }} />
                    <Legend verticalAlign="top" height={30} iconSize={10} wrapperStyle={legendStyle} />
                    <Scatter name={t("unc.perfect")} data={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} line={{ stroke: C.ideal, strokeDasharray: "4 4", strokeWidth: 1.5 }} shape={() => <g />} legendType="plainline" isAnimationActive={false} />
                    <Scatter name={t("unc.raw")} data={g.reliability_bins_raw_lr.filter((b) => b.n).map((b) => ({ x: b.confidence, y: b.accuracy, n: b.n }))} fill={C.ref} line={{ stroke: C.ref, strokeWidth: 2 }} isAnimationActive={false} />
                    <Scatter name={t("unc.ensemble")} data={g.reliability_bins.filter((b) => b.n).map((b) => ({ x: b.confidence, y: b.accuracy, n: b.n }))} fill={C.main} line={{ stroke: C.main, strokeWidth: 2 }} isAnimationActive={false} />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="panel p-6" aria-labelledby="rc">
              <SectionTitle id="rc" hint={t("unc.riskcovHint")}>{t("unc.riskcov")}</SectionTitle>
              <div className="h-72">
                <ResponsiveContainer>
                  <ScatterChart margin={{ top: 8, right: 12, bottom: 24, left: 0 }}>
                    <CartesianGrid stroke={C.grid} />
                    <XAxis type="number" dataKey="x" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} label={{ value: t("unc.coverage"), position: "insideBottom", offset: -14, fill: C.tick, fontSize: 12 }} />
                    <YAxis type="number" dataKey="y" domain={[0.5, 1]} ticks={[0.5, 0.6, 0.7, 0.8, 0.9, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} width={48} />
                    <Tooltip content={<ChartTip xl={t("unc.coverage")} yl={t("unc.selacc")} lang={lang} />} cursor={{ strokeDasharray: "3 3", stroke: C.axis }} />
                    <Legend verticalAlign="top" height={30} iconSize={10} wrapperStyle={legendStyle} />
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

          <div className="grid gap-4 lg:grid-cols-[2fr_3fr]">
            <section className="panel h-fit p-6" aria-labelledby="cr">
              <SectionTitle id="cr">{t("unc.classReasons", { c: classCode ?? "…" })}</SectionTitle>
              {s.loading && <Loading />}
              {s.error && <ErrorBlock error={s.error} onRetry={s.retry} />}
              {s.data && (
                <HBars labelW="11rem" rows={Object.entries(s.data.abstention_by_reason).map(([k, cell]) => ({ key: k, label: t(`reason.${k}`), cell }))} />
              )}
            </section>
            <section className="panel p-6" aria-labelledby="ex">
              <SectionTitle id="ex">{t("unc.example")}</SectionTitle>
              {ex.loading && <Loading />}
              {ex.error && <ErrorBlock error={ex.error} onRetry={ex.retry} />}
              {ex.data && <ExampleCard ex={ex.data} tau={mm.thresholds.tau} />}
            </section>
          </div>
        </div>
      )}
    </>
  );
}
