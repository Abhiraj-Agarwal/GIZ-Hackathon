import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, useAppState, useDomainName } from "../state";
import { DOMAINS, isSuppressed, type ClassSummary, type Domain, type Tip } from "../types";
import { CountValue, Empty, ErrorBlock, HBars, Interp, Loading, More, PageHeader, RateValue, SectionTitle, useLoad } from "../components/ui";
import { CompetenceStrip, DomainDetails, DomainRow, Drawer, weekLabel } from "../components/viz";

/** One lesson as one row: title, why, minutes. The activity opens in place. */
function Lesson({ tip, classCode, open }: { tip: Tip; classCode: string; open: boolean }) {
  const { t, pick } = useI18n();
  const [fb, setFb] = useState(tip.feedback);
  const [sent, setSent] = useState<boolean | null>(null);
  const vote = async (useful: boolean) => {
    const r = await api.tipFeedback(classCode, tip.id, useful);
    setFb({ useful: r.useful, not_useful: r.not_useful });
    setSent(useful);
  };
  const voteCls = (on: boolean) => `btn btn-sm ${on ? "btn-primary" : "btn-secondary"}`;
  const materials = pick(tip.materials);
  return (
    <details open={open} className="more group border-t border-[color:var(--rule)] py-4 first-of-type:border-t-0 first-of-type:pt-0">
      <summary className="grid cursor-pointer list-none grid-cols-[1fr_auto] items-baseline gap-x-6 gap-y-1 [&::-webkit-details-marker]:hidden">
        <h3 className="text-[17px] font-semibold leading-snug text-ink-900">{pick(tip.title)}</h3>
        <span className="whitespace-nowrap text-sm text-ink-500">
          {t("tips.minutes", { m: tip.minutes })} <span className="more-mark ml-1 inline-block w-[1ch] font-mono text-accent" aria-hidden />
        </span>
        <p className="col-span-2 text-sm leading-relaxed text-ink-500 sm:col-span-1">{pick(tip.why)}</p>
      </summary>
      <div className="max-w-[64ch] space-y-2.5 pt-4 text-[15px] leading-relaxed text-ink-900">
        <p>{pick(tip.activity)}</p>
        {pick(tip.adaptation) && <p className="text-sm text-ink-500">{pick(tip.adaptation)}</p>}
        <p className="text-sm text-ink-500">
          {materials && materials !== "–" && <>{t("tips.need")}: {materials} · </>}
          <span className="inline-block h-2 w-2 rounded-full align-middle" style={{ background: DOMAIN_COLOR[tip.domain] }} aria-hidden /> <span className="font-mono text-[12px]">{tip.competence_id}</span> {pick(tip.competence_short)}
          {tip.data_quality && <> · {t("tips.dataQuality")}</>}
          {!tip.fired && <> · {t("tips.positive")}</>}
        </p>
        <div className="flex flex-wrap items-center gap-2 pt-1.5 text-sm text-ink-500">
          <span>{t("tips.useful")}</span>
          <button onClick={() => vote(true)} aria-pressed={sent === true} className={voteCls(sent === true)}>{t("tips.yesShort")}</button>
          <button onClick={() => vote(false)} aria-pressed={sent === false} className={voteCls(sent === false)}>{t("tips.noShort")}</button>
          <span className="num ml-1 text-xs" aria-live="polite">{fb.useful + fb.not_useful > 0 ? t("tips.votes", { u: fb.useful, n: fb.not_useful }) : t("tips.noVotes")}</span>
        </div>
      </div>
    </details>
  );
}

export default function ClassPage() {
  const { t, lang } = useI18n();
  const { classCode, week, setWeeks, version, classes, loadError, health } = useAppState();
  const dn = useDomainName();
  const [open, setOpen] = useState<Domain | null>(null);
  const sum = useLoad<ClassSummary | null>(
    () => (classCode ? api.summary(classCode, week) : Promise.resolve(null)), [classCode, week, version]);
  const tips = useLoad(() => (classCode ? api.tips(classCode, week) : Promise.resolve(null)), [classCode, week, version]);
  const data = sum.data;
  useEffect(() => { if (data) setWeeks(data.weeks); }, [data, setWeeks]);

  if (loadError) return <ErrorBlock error={new Error(loadError)} />;
  if (classes && classes.classes.length === 0) return <Empty>{t("common.noClass")}</Empty>;
  const scope = classCode ? (week ? `${classCode} · ${weekLabel(week, lang)}` : classCode) : "…";
  const k = health?.k_min_group ?? 5;
  const strong = "num font-semibold text-ink-900";

  return (
    <>
      <PageHeader title={t("cls.title", { c: scope })} lead={data && (
        <>
          <p>
            <Interp text={t("cls.summary")} values={{
              n: <CountValue cell={data.n_logs} className={strong} />,
              blind: <RateValue cell={data.blind_acceptance_rate} className={strong} />,
              abst: <RateValue cell={data.abstention_rate} className={strong} />,
              pii: <CountValue cell={data.pii_rejections} className={strong} />,
            }} />
          </p>
          <p className="mt-2 flex items-center gap-2 text-[13px]"><ShieldCheck className="h-3.5 w-3.5 shrink-0 text-accent" aria-hidden />{t("cls.privacy", { k })}</p>
        </>
      )} />
      {sum.loading && !data && <Loading h="h-64" />}
      {sum.error && <ErrorBlock error={sum.error} onRetry={sum.retry} />}
      {data && (
        <div className="section-rule">
          <section aria-labelledby="dom">
            <SectionTitle id="dom">{t("ov.domains")}</SectionTitle>
            <div className="space-y-1">
              {DOMAINS.map((d) => <DomainRow key={d} code={d} agg={data.domains[d]} active={open === d} onOpen={() => setOpen(d)} />)}
            </div>
          </section>

          <section aria-labelledby="next">
            <SectionTitle id="next">{t("cls.lessons")}</SectionTitle>
            {tips.loading && !tips.data && <Loading />}
            {tips.error && <ErrorBlock error={tips.error} onRetry={tips.retry} />}
            {tips.data && tips.data.tips.length === 0 && <Empty>{t("common.noData")}</Empty>}
            {tips.data && classCode && tips.data.tips.map((tip, i) => (
              <Lesson key={`${classCode}-${week}-${tip.id}`} tip={tip} classCode={classCode} open={i === 0} />
            ))}
          </section>

          <More label={t("cls.more")} className="!pt-0">
            <div className="space-y-10">
              <section aria-labelledby="strip">
                <SectionTitle id="strip" hint={t("ov.stripHint")}>{t("ov.strip")}</SectionTitle>
                <CompetenceStrip strip={data.competence_strip} selected={open} />
              </section>
              <div className="grid gap-10 lg:grid-cols-2">
                <section aria-labelledby="ver">
                  <SectionTitle id="ver">{t("ov.verification")}</SectionTitle>
                  <HBars rows={Object.entries(data.verification_mix).map(([key, cell]) => ({ key, label: t(`verif.${key}`), cell }))} />
                </section>
                <section aria-labelledby="conf">
                  <SectionTitle id="conf" hint={t("ov.confidenceHint")}>{t("ov.confidence")}</SectionTitle>
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-ink-500">
                        <th className="pb-2.5 font-normal" />
                        {(["accept", "change", "reject"] as const).map((d) => <th key={d} scope="col" className="pb-2.5 text-right font-normal">{t(`decision.${d}`)}</th>)}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[color:var(--rule)] border-t border-[color:var(--rule)]">
                      {(["high", "mid", "low"] as const).map((lvl) => (
                        <tr key={lvl}>
                          <th scope="row" className="py-2.5 text-left font-normal text-ink-700">{t(`ov.conf.${lvl}`)}</th>
                          {(["accept", "change", "reject"] as const).map((d) => (
                            <td key={d} className="py-2.5 text-right text-ink-900"><CountValue cell={data.self_confidence_vs_decision[lvl][d]} /></td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!isSuppressed(data.n_classified) && (
                    <p className="mt-4 text-xs text-ink-500">
                      {t("unc.metric.cov")}: <span className="num text-ink-900">{pct((data.n_classified as { share?: number | null }).share ?? null, lang)}</span>
                    </p>
                  )}
                </section>
              </div>
            </div>
          </More>
        </div>
      )}
      {data && (
          <Drawer open={open !== null} onClose={() => setOpen(null)} title={open ? `${dn(open, lang)} · ${scope}` : ""} domain={open}>
            {open && <DomainDetails code={open} agg={data.domains[open]} label={data.aggregate_label} />}
          </Drawer>
      )}
    </>
  );
}
