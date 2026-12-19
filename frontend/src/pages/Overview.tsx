import { useEffect, useState } from "react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { useAppState, useDomainName } from "../state";
import { DOMAINS, isSuppressed, type ClassSummary, type CountCell, type Domain, type RateCell } from "../types";
import { CountValue, Empty, ErrorBlock, HBars, Loading, PageHeader, RateValue, SectionTitle, Stat, useLoad } from "../components/ui";
import { CompetenceStrip, DomainCard, DomainDetails, Drawer, weekLabel } from "../components/viz";

function Kpi({ label, cell, rate }: { label: string; cell?: CountCell; rate?: RateCell }) {
  return <Stat label={label}>{rate ? <RateValue cell={rate} /> : <CountValue cell={cell} />}</Stat>;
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
        <div className="space-y-10">
          <section aria-label={t("ov.kpis")} className="panel grid grid-cols-2 gap-px overflow-hidden bg-[color:var(--rule)] lg:grid-cols-4">
            <Kpi label={t("kpi.logs")} cell={data.n_logs} />
            <Kpi label={t("kpi.blind")} rate={data.blind_acceptance_rate} />
            <Kpi label={t("kpi.abstention")} rate={data.abstention_rate} />
            <Kpi label={t("kpi.pii")} cell={data.pii_rejections} />
          </section>

          <section aria-labelledby="dom">
            <SectionTitle id="dom" hint={t("ov.domainsHint")}>{t("ov.domains")}</SectionTitle>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {DOMAINS.map((d) => <DomainCard key={d} code={d} agg={data.domains[d]} active={open === d} onOpen={() => setOpen(d)} />)}
            </div>
          </section>

          <section aria-labelledby="strip" className="panel p-6">
            <SectionTitle id="strip" hint={t("ov.stripHint")}>{t("ov.strip")}</SectionTitle>
            <CompetenceStrip strip={data.competence_strip} selected={open} />
          </section>

          <div className="grid gap-4 lg:grid-cols-2">
            <section aria-labelledby="ver" className="panel p-6">
              <SectionTitle id="ver">{t("ov.verification")}</SectionTitle>
              <HBars rows={Object.entries(data.verification_mix).map(([k, cell]) => ({ key: k, label: t(`verif.${k}`), cell }))} />
            </section>
            <section aria-labelledby="conf" className="panel p-6">
              <SectionTitle id="conf" hint={t("ov.confidenceHint")}>{t("ov.confidence")}</SectionTitle>
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-ink-500">
                    <th className="pb-2.5 font-normal" />
                    {(["accept", "change", "reject"] as const).map((d) => <th key={d} scope="col" className="pb-2.5 text-right font-normal">{t(`decision.${d}`)}</th>)}
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-200 border-t border-ink-200">
                  {(["high", "mid", "low"] as const).map((lvl) => (
                    <tr key={lvl}>
                      <th scope="row" className="py-2.5 text-left font-normal text-ink-700">{t(`ov.conf.${lvl}`)}</th>
                      {(["accept", "change", "reject"] as const).map((d) => (
                        <td key={d} className="py-2.5 text-right font-semibold text-ink-900"><CountValue cell={data.self_confidence_vs_decision[lvl][d]} /></td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              {!isSuppressed(data.n_classified) && (
                <p className="mt-4 text-xs text-ink-500">
                  {t("unc.metric.cov")}: <span className="num font-semibold text-ink-900">{pct((data.n_classified as { share?: number | null }).share ?? null, lang)}</span>
                </p>
              )}
            </section>
          </div>

          <Drawer open={open !== null} onClose={() => setOpen(null)} title={open ? `${dn(open, lang)} · ${scope}` : ""} domain={open}>
            {open && <DomainDetails code={open} agg={data.domains[open]} label={data.aggregate_label} />}
          </Drawer>
        </div>
      )}
    </>
  );
}
