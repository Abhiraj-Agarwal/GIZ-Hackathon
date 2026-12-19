import { useState } from "react";
import { Clock, Database, PackageOpen, ThumbsDown, ThumbsUp } from "lucide-react";
import { api } from "../api";
import { useI18n } from "../i18n";
import { DOMAIN_COLOR, DOMAIN_TINT, useAppState } from "../state";
import type { Tip } from "../types";
import { Empty, ErrorBlock, Loading, PageHeader, useLoad } from "../components/ui";
import { weekLabel } from "../components/viz";

function TipCard({ tip, classCode }: { tip: Tip; classCode: string }) {
  const { t, pick } = useI18n();
  const [fb, setFb] = useState(tip.feedback);
  const [sent, setSent] = useState<boolean | null>(null);
  const vote = async (useful: boolean) => {
    const r = await api.tipFeedback(classCode, tip.id, useful);
    setFb({ useful: r.useful, not_useful: r.not_useful });
    setSent(useful);
  };
  const color = DOMAIN_COLOR[tip.domain];
  const voteCls = (on: boolean) => `btn btn-sm ${on ? "btn-primary" : "btn-secondary"}`;
  return (
    <article className="panel flex flex-col overflow-hidden">
      <div className="flex flex-wrap items-center gap-1.5 px-6 pt-6">
        <span className="chip font-semibold" style={{ background: DOMAIN_TINT[tip.domain] }}>
          <span className="h-2 w-2 rounded-full" style={{ background: color }} aria-hidden />
          <span className="font-mono text-[12px]">{tip.competence_id}</span> {pick(tip.competence_short)}
        </span>
        {tip.data_quality && (
          <span className="chip border border-[#e2b25c] bg-[#fdf3dc] text-[#5a3a05]">
            <Database className="h-3.5 w-3.5" aria-hidden /> {t("tips.dataQuality")}
          </span>
        )}
        {!tip.fired && <span className="chip bg-[#dff3ea] text-[#0b4a35]">{t("tips.positive")}</span>}
        <span className="ml-auto inline-flex items-center gap-1 text-sm text-ink-500"><Clock className="h-3.5 w-3.5" aria-hidden />{t("tips.minutes", { m: tip.minutes })}</span>
      </div>
      <h2 className="px-6 pt-4 text-[23px] font-semibold leading-snug tracking-[-0.02em] text-ink-900">{pick(tip.title)}</h2>
      <p className="mx-6 mt-4 rounded-sm px-4 py-3 text-sm leading-relaxed text-ink-700" style={{ background: DOMAIN_TINT[tip.domain], boxShadow: `inset 2px 0 0 ${color}` }}>
        <span className="font-semibold text-ink-900">{t("tips.why")}: </span>{pick(tip.why)}
      </p>
      <div className="flex-1 space-y-3 px-6 py-5 text-[15px] leading-relaxed text-ink-900">
        <p>{pick(tip.activity)}</p>
        {pick(tip.adaptation) && <p className="text-sm text-ink-700"><span className="font-semibold text-ink-900">{t("tips.adapt")}: </span>{pick(tip.adaptation)}</p>}
        {pick(tip.materials) && pick(tip.materials) !== "–" && (
          <p className="flex items-start gap-1.5 text-sm text-ink-700"><PackageOpen className="mt-0.5 h-4 w-4 shrink-0 text-ink-500" aria-hidden />{pick(tip.materials)}</p>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t border-[color:var(--rule)] bg-white/50 px-6 py-3.5">
        <span className="text-sm font-medium text-ink-700">{t("tips.useful")}</span>
        <span className="num ml-auto text-xs text-ink-500" aria-live="polite">{t("tips.votes", { u: fb.useful, n: fb.not_useful })}</span>
        <div className="flex basis-full flex-wrap gap-2 pt-1">
          <button onClick={() => vote(true)} aria-pressed={sent === true} className={voteCls(sent === true)}>
            <ThumbsUp className="h-4 w-4" aria-hidden /> {t("tips.yes")}
          </button>
          <button onClick={() => vote(false)} aria-pressed={sent === false} className={voteCls(sent === false)}>
            <ThumbsDown className="h-4 w-4" aria-hidden /> {t("tips.no")}
          </button>
        </div>
      </div>
    </article>
  );
}

export default function Tips() {
  const { t, lang } = useI18n();
  const { classCode, week, version } = useAppState();
  const { data, error, loading, retry } = useLoad(
    () => (classCode ? api.tips(classCode, week) : Promise.resolve(null)), [classCode, week, version]);
  const scope = classCode ? (week ? `${classCode} · ${weekLabel(week, lang)}` : classCode) : "…";
  return (
    <>
      <PageHeader title={t("tips.title")} lead={t("tips.lead", { c: scope })} />
      {loading && !data && <Loading h="h-64" />}
      {error && <ErrorBlock error={error} onRetry={retry} />}
      {data && data.tips.length === 0 && <Empty>{t("common.noData")}</Empty>}
      {data && classCode && (
        <div className="grid gap-4 xl:grid-cols-3">
          {data.tips.map((tip) => <TipCard key={`${classCode}-${week}-${tip.id}`} tip={tip} classCode={classCode} />)}
        </div>
      )}
    </>
  );
}
