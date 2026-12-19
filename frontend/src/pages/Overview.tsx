import { useEffect, useState } from "react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, useAppState, useDomainName } from "../state";
import { DOMAINS, isSuppressed, type ClassSummary, type CountCell, type Domain, type RateCell } from "../types";
import { CountValue, Empty, ErrorBlock, Loading, PageHeader, RateValue, SectionTitle, useLoad } from "../components/ui";
import { CompetenceStrip, DomainCard, DomainDetails, Drawer, weekLabel } from "../components/viz";

function Kpi({ label, cell, rate }: { label: string; cell?: CountCell; rate?: RateCell }) {
  return (
    <div className="bg-white px-4 py-3 sm:px-5">
      <div className="text-sm text-ink-500">{label}</div>
      <div className="mt-0.5 text-2xl font-bold text-ink-900">
        {rate ? <RateValue cell={rate} /> : <CountValue cell={cell} />}
      </div>
    </div>
  );
}

function HBars({ rows }: { rows: { key: string; label: string; cell: CountCell }[] }) {
  const max = Math.max(1, ...rows.map((r) => (isSuppressed(r.cell) ? 0 : r.cell.n)));
  return (
    <ul className="space-y-2">
      {rows.map((r) => (
        <li key={r.key} className="grid grid-cols-[10.5rem_1fr_2.5rem] items-center gap-3 text-sm">
          <span className="text-ink-700">{r.label}</span>
          <span className="h-2.5 rounded-[4px] bg-ink-100">
            {!isSuppressed(r.cell) && <span className="block h-2.5 rounded-[4px] bg-ink-700" style={{ width: `${(r.cell.n / max) * 100}%` }} />}
            {isSuppressed(r.cell) && <span className="hatch block h-2.5 w-full rounded-[4px]" />}
          </span>
          <CountValue cell={r.cell} className="text-right font-bold text-ink-900" />
        </li>
      ))}
    </ul>
  );
}

export default function Overview() {
  const { t, lang } = useI18n();
  const { classCode, week, setWeeks, version, classes, loadError } = useAppState();
  const dn = useDomainName();
  const [open, setOpen] = useState<Domain | null>(null);
  const { data, error, loading, retry } = useLoad<ClassSummary | null>(
    () => (classCode ? api.summary(classCode, week) : Promise.resolve(null)), [classCode, week, version]);
  useEffect(() => { if (data) setWeeks(data.weeks); }, [data, setWeeks]);

  if (loadError) return <ErrorBlock error={new Error(loadError)} />;
  if (classes && classes.classes.length === 0) return <Empty>{t("common.noClass")}</Empty>;
  const scope = classCode ? (week ? `${classCode} · ${weekLabel(week, lang)}` : classCode) : "…";

  return (
    <>
      <PageHeader title={t("ov.title")} lead={t("ov.lead", { c: scope })} />
      {loading && !data && <Loading h="h-64" />}
      {error && <ErrorBlock error={error} onRetry={retry} />}
      {data && (
        <div className="space-y-8">
          <section aria-label="KPIs" className="grid grid-cols-2 gap-px overflow-hidden rounded-[10px] border border-ink-200 bg-ink-200 lg:grid-cols-4">
            <Kpi label={t("kpi.logs")} cell={data.n_logs} />
            <Kpi label={t("kpi.blind")} rate={data.blind_acceptance_rate} />
            <Kpi label={t("kpi.abstention")} rate={data.abstention_rate} />
            <Kpi label={t("kpi.pii")} cell={data.pii_rejections} />
          </section>

          <section aria-labelledby="dom">
            <SectionTitle id="dom" hint={t("ov.domainsHint")}>{t("ov.domains")}</SectionTitle>
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              {DOMAINS.map((d) => <DomainCard key={d} code={d} agg={data.domains[d]} active={open === d} onOpen={() => setOpen(d)} />)}
            </div>
          </section>

          <section aria-labelledby="strip" className="panel p-5">
            <SectionTitle id="strip" hint={t("ov.stripHint")}>{t("ov.strip")}</SectionTitle>
            <CompetenceStrip strip={data.competence_strip} selected={open} />
          </section>

          <div className="grid gap-4 lg:grid-cols-2">
            <section aria-labelledby="ver" className="panel p-5">
              <SectionTitle id="ver">{t("ov.verification")}</SectionTitle>
              <HBars rows={Object.entries(data.verification_mix).map(([k, cell]) => ({ key: k, label: t(`verif.${k}`), cell }))} />
            </section>
            <section aria-labelledby="conf" className="panel p-5">
              <SectionTitle id="conf" hint={t("ov.confidenceHint")}>{t("ov.confidence")}</SectionTitle>
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-ink-500">
                    <th className="pb-2 font-normal" />
                    {(["accept", "change", "reject"] as const).map((d) => <th key={d} scope="col" className="pb-2 text-right font-normal">{t(`decision.${d}`)}</th>)}
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {(["high", "mid", "low"] as const).map((lvl) => (
                    <tr key={lvl}>
                      <th scope="row" className="py-2 text-left font-normal text-ink-700">{t(`ov.conf.${lvl}`)}</th>
                      {(["accept", "change", "reject"] as const).map((d) => (
                        <td key={d} className="py-2 text-right font-bold"><CountValue cell={data.self_confidence_vs_decision[lvl][d]} /></td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              {!isSuppressed(data.n_classified) && (
                <p className="mt-3 text-xs text-ink-500">
                  {t("unc.metric.cov")}: {pct((data.n_classified as { share?: number | null }).share ?? null, lang)}
                </p>
              )}
            </section>
          </div>

          <Drawer open={open !== null} onClose={() => setOpen(null)} title={open ? `${dn(open, lang)} · ${scope}` : ""}
            accent={open ? DOMAIN_COLOR[open] : undefined}>
            {open && <DomainDetails code={open} agg={data.domains[open]} label={data.aggregate_label} />}
          </Drawer>
        </div>
      )}
    </>
  );
}
