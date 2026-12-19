import { CartesianGrid, ReferenceDot, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, Legend } from "recharts";
import { CheckCircle2, AlertCircle } from "lucide-react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { useAppState } from "../state";
import { isSuppressed } from "../types";
import { CountValue, ErrorBlock, Loading, PageHeader, SectionTitle, useLoad } from "../components/ui";
import { ExampleCard } from "../components/explain";

const AXIS = { stroke: "#a9b1bd", tick: { fill: "#5b6678", fontSize: 12 } };

function Tile({ label, value, target, met }: { label: string; value: string; target: string; met: boolean }) {
  const { t } = useI18n();
  return (
    <div className="bg-white px-5 py-4">
      <div className="text-sm text-ink-500">{label}</div>
      <div className="num mt-0.5 text-[2rem] font-bold leading-none text-ink-900">{value}</div>
      <div className={`mt-1.5 inline-flex items-center gap-1 text-xs ${met ? "text-emerald-800" : "text-amber-800"}`}>
        {met ? <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> : <AlertCircle className="h-3.5 w-3.5" aria-hidden />}
        {met ? t("unc.metric.target", { t: target }) : t("unc.metric.missed", { t: target })}
      </div>
    </div>
  );
}

function ChartTip({ active, payload, xl, yl, lang }: { active?: boolean; payload?: { payload: { x: number; y: number; n?: number } }[]; xl: string; yl: string; lang: "de" | "en" }) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  return (
    <div className="rounded-md bg-ink-900 px-2.5 py-1.5 text-xs text-white shadow-lg">
      <div>{xl}: <strong>{pct(p.x, lang, 1)}</strong></div>
      <div>{yl}: <strong>{pct(p.y, lang, 1)}</strong></div>
      {p.n != null && <div>n = {p.n}</div>}
    </div>
  );
}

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
        <div className="space-y-8">
          <section aria-labelledby="head">
            <SectionTitle id="head">{t("unc.headline")}</SectionTitle>
            <div className="grid gap-px overflow-hidden rounded-[10px] border border-ink-200 bg-ink-200 sm:grid-cols-3">
              <Tile label={t("unc.metric.sel")} value={pct(g.selective_accuracy, lang, 1)} target={`≥ ${pct(mm.targets.selective_accuracy, lang)}`} met={mm.targets_met.selective_accuracy_at_configured_thresholds} />
              <Tile label={t("unc.metric.cov")} value={pct(g.coverage, lang, 1)} target={`≥ ${pct(mm.targets.coverage, lang)}`} met={mm.targets_met.coverage_at_configured_thresholds} />
              <Tile label={t("unc.metric.ece")} value={g.ece_final_ensemble.toFixed(3)} target={`≤ ${mm.targets.ece}`} met={mm.targets_met.ece_final_ensemble} />
            </div>
            <div className="mt-4 max-w-prose space-y-2 text-[15px] leading-relaxed text-ink-700">
              <p>{t("unc.explain1", { tau: mm.thresholds.tau, delta: mm.thresholds.delta })}</p>
              <p>{t("unc.explain2", { cov: pct(g.coverage, lang), acc: pct(g.selective_accuracy, lang) })}</p>
              <p>{t("unc.explain3")}</p>
            </div>
          </section>

          <div className="grid gap-4 lg:grid-cols-2">
            <section className="panel p-5" aria-labelledby="rel">
              <SectionTitle id="rel" hint={t("unc.reliabilityHint", { n: g.n_domain_labelled })}>{t("unc.reliability")}</SectionTitle>
              <div className="h-72">
                <ResponsiveContainer>
                  <ScatterChart margin={{ top: 8, right: 12, bottom: 24, left: 0 }}>
                    <CartesianGrid stroke="#e9ecf1" />
                    <XAxis type="number" dataKey="x" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} label={{ value: t("unc.confidence"), position: "insideBottom", offset: -14, fill: "#5b6678", fontSize: 12 }} />
                    <YAxis type="number" dataKey="y" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} width={48} />
                    <Tooltip content={<ChartTip xl={t("unc.confidence")} yl={t("unc.accuracy")} lang={lang} />} />
                    <Legend verticalAlign="top" height={28} iconSize={10} wrapperStyle={{ fontSize: 12, color: "#334155" }} />
                    <Scatter name={t("unc.perfect")} data={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} line={{ stroke: "#a9b1bd", strokeDasharray: "4 4", strokeWidth: 1.5 }} shape={() => <g />} legendType="plainline" isAnimationActive={false} />
                    <Scatter name={t("unc.raw")} data={g.reliability_bins_raw_lr.filter((b) => b.n).map((b) => ({ x: b.confidence, y: b.accuracy, n: b.n }))} fill="#f47230" line={{ stroke: "#f47230", strokeWidth: 2 }} isAnimationActive={false} />
                    <Scatter name={t("unc.ensemble")} data={g.reliability_bins.filter((b) => b.n).map((b) => ({ x: b.confidence, y: b.accuracy, n: b.n }))} fill="#257de0" line={{ stroke: "#257de0", strokeWidth: 2 }} isAnimationActive={false} />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="panel p-5" aria-labelledby="rc">
              <SectionTitle id="rc" hint={t("unc.riskcovHint")}>{t("unc.riskcov")}</SectionTitle>
              <div className="h-72">
                <ResponsiveContainer>
                  <ScatterChart margin={{ top: 8, right: 12, bottom: 24, left: 0 }}>
                    <CartesianGrid stroke="#e9ecf1" />
                    <XAxis type="number" dataKey="x" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} label={{ value: t("unc.coverage"), position: "insideBottom", offset: -14, fill: "#5b6678", fontSize: 12 }} />
                    <YAxis type="number" dataKey="y" domain={[0.5, 1]} ticks={[0.5, 0.6, 0.7, 0.8, 0.9, 1]} {...AXIS} tickFormatter={(v) => pct(v, lang)} width={48} />
                    <Tooltip content={<ChartTip xl={t("unc.coverage")} yl={t("unc.selacc")} lang={lang} />} />
                    <Legend verticalAlign="top" height={28} iconSize={10} wrapperStyle={{ fontSize: 12, color: "#334155" }} />
                    <ReferenceLine y={mm.targets.selective_accuracy} stroke="#b45309" strokeDasharray="3 3" />
                    <ReferenceLine x={mm.targets.coverage} stroke="#b45309" strokeDasharray="3 3" />
                    <Scatter name={t("unc.synthetic")} data={mm.synthetic_in_sample.risk_coverage.map((p) => ({ x: p.coverage, y: p.selective_accuracy }))} fill="#a9b1bd" line={{ stroke: "#a9b1bd", strokeWidth: 2 }} shape={() => <g />} legendType="plainline" isAnimationActive={false} />
                    <Scatter name={t("unc.golden")} data={g.risk_coverage.map((p) => ({ x: p.coverage, y: p.selective_accuracy }))} fill="#257de0" line={{ stroke: "#257de0", strokeWidth: 2 }} shape={() => <g />} legendType="plainline" isAnimationActive={false} />
                    <ReferenceDot x={g.coverage} y={g.selective_accuracy} r={6} fill="#257de0" stroke="#fff" strokeWidth={2} />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          <div className="grid gap-4 lg:grid-cols-[2fr_3fr]">
            <section className="panel p-5" aria-labelledby="cr">
              <SectionTitle id="cr">{t("unc.classReasons", { c: classCode ?? "…" })}</SectionTitle>
              {s.loading && <Loading />}
              {s.error && <ErrorBlock error={s.error} onRetry={s.retry} />}
              {s.data && (
                <ul className="space-y-2">
                  {Object.entries(s.data.abstention_by_reason).map(([k, cell]) => {
                    const max = Math.max(1, ...Object.values(s.data!.abstention_by_reason).map((c) => (isSuppressed(c) ? 0 : c.n)));
                    return (
                      <li key={k} className="grid grid-cols-[11rem_1fr_2.5rem] items-center gap-3 text-sm">
                        <span className="text-ink-700">{t(`reason.${k}`)}</span>
                        <span className="h-2.5 rounded-[4px] bg-ink-100">
                          {isSuppressed(cell) ? <span className="hatch block h-2.5 w-full rounded-[4px]" /> :
                            <span className="block h-2.5 rounded-[4px] bg-ink-700" style={{ width: `${(cell.n / max) * 100}%` }} />}
                        </span>
                        <CountValue cell={cell} className="text-right font-bold" />
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>
            <section className="panel p-5" aria-labelledby="ex">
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
