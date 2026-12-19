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
  return (
    <article className="panel flex flex-col overflow-hidden">
      <div className="flex flex-wrap items-center gap-2 px-5 pt-5">
        <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-sm font-bold text-ink-900" style={{ background: DOMAIN_TINT[tip.domain] }}>
          <span className="h-2 w-2 rounded-full" style={{ background: color }} aria-hidden />
          {tip.competence_id} · {pick(tip.competence_short)}
        </span>
        {tip.data_quality && (
          <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-sm text-amber-900">
            <Database className="h-3.5 w-3.5" aria-hidden /> {t("tips.dataQuality")}
          </span>
        )}
        {!tip.fired && <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-sm text-emerald-900">{t("tips.positive")}</span>}
        <span className="ml-auto inline-flex items-center gap-1 text-sm text-ink-500"><Clock className="h-3.5 w-3.5" aria-hidden />{t("tips.minutes", { m: tip.minutes })}</span>
      </div>
      <h2 className="px-5 pt-3 text-xl font-bold leading-snug text-ink-900">{pick(tip.title)}</h2>
      <p className="mx-5 mt-3 rounded-md border-l-4 bg-ink-50 px-3 py-2 text-sm text-ink-700" style={{ borderColor: color }}>
        <span className="font-bold text-ink-900">{t("tips.why")}: </span>{pick(tip.why)}
      </p>
      <div className="flex-1 space-y-3 px-5 py-4 text-[15px] leading-relaxed text-ink-900">
        <p>{pick(tip.activity)}</p>
        {pick(tip.adaptation) && <p className="text-sm text-ink-700"><span className="font-bold">{t("tips.adapt")}: </span>{pick(tip.adaptation)}</p>}
        {pick(tip.materials) && pick(tip.materials) !== "–" && (
          <p className="flex items-start gap-1.5 text-sm text-ink-700"><PackageOpen className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />{pick(tip.materials)}</p>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t border-ink-200 px-5 py-3">
        <span className="text-sm text-ink-500">{t("tips.useful")}</span>
        <button onClick={() => vote(true)} aria-pressed={sent === true}
          className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-sm ${sent === true ? "border-ink-900 bg-ink-900 text-white" : "border-ink-200 hover:bg-ink-50"}`}>
          <ThumbsUp className="h-4 w-4" aria-hidden /> {t("tips.yes")}
        </button>
        <button onClick={() => vote(false)} aria-pressed={sent === false}
          className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-sm ${sent === false ? "border-ink-900 bg-ink-900 text-white" : "border-ink-200 hover:bg-ink-50"}`}>
          <ThumbsDown className="h-4 w-4" aria-hidden /> {t("tips.no")}
        </button>
        <span className="num ml-auto text-xs text-ink-400" aria-live="polite">{t("tips.votes", { u: fb.useful, n: fb.not_useful })}</span>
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
