import { CartesianGrid, Legend, ReferenceDot, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { pct, useI18n } from "../i18n";
import type { Metrics } from "../types";
import { SectionTitle } from "./ui";

/**
 * The two calibration charts. Lazy-loaded on first "More" open, so Recharts never ships with the page.
 * Each chart is a figure whose text alternative states what it plots; the drawn SVG is hidden from assistive
 * technology because the figures it plots are already printed as text on the page.
 */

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

export default function CalibrationCharts({ mm }: { mm: Metrics }) {
  const { t, lang } = useI18n();
  const g = mm.golden;
  return (
    <div className="grid gap-10 lg:grid-cols-2">
      <section aria-labelledby="rel">
        <SectionTitle id="rel" hint={t("unc.reliabilityHint", { n: g.n_domain_labelled })}>{t("unc.reliability")}</SectionTitle>
        <figure className="h-72" role="img" aria-label={t("chart.reliability")}>
          <div className="h-full" aria-hidden>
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
        </figure>
      </section>
      <section aria-labelledby="rc">
        <SectionTitle id="rc" hint={t("unc.riskcovHint")}>{t("unc.riskcov")}</SectionTitle>
        <figure className="h-72" role="img" aria-label={t("chart.riskcov")}>
          <div className="h-full" aria-hidden>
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
        </figure>
      </section>
    </div>
  );
}
