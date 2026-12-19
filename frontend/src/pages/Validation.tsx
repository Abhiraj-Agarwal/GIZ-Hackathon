import { useEffect, useState } from "react";
import { HelpCircle, Play, RotateCcw } from "lucide-react";
import { api } from "../api";
import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, useAppState, useDomainName } from "../state";
import { DOMAINS, type ValidationItem } from "../types";
import { Empty, ErrorBlock, Loading, PageHeader, SectionTitle, useLoad } from "../components/ui";

const choice = "btn btn-secondary h-12 justify-start gap-2.5 px-3.5 text-left";

export default function Validation() {
  const { t, lang, pick } = useI18n();
  const { classCode } = useAppState();
  const dn = useDomainName();
  const [items, setItems] = useState<ValidationItem[] | null>(null);
  const [i, setI] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<Error | null>(null);
  const [tick, setTick] = useState(0);
  const ag = useLoad(() => (classCode ? api.agreement(classCode) : Promise.resolve(null)), [classCode, tick]);

  useEffect(() => { setItems(null); setI(0); }, [classCode]);

  const start = async () => {
    if (!classCode) return;
    setBusy(true); setErr(null);
    try { setItems((await api.sample(classCode, 10)).items); setI(0); } catch (e) { setErr(e as Error); }
    setBusy(false);
  };
  const label = async (value: string) => {
    if (!items || busy) return;
    setBusy(true);
    try { await api.label(items[i].item_id, { label: value }); setI((x) => x + 1); setTick((x) => x + 1); }
    catch (e) { setErr(e as Error); }
    setBusy(false);
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!items || i >= items.length || (e.target as HTMLElement)?.tagName === "SELECT") return;
      const map: Record<string, string> = { "1": "ENG", "2": "CRE", "3": "MAN", "4": "SHA", "5": "unclear" };
      if (map[e.key]) label(map[e.key]);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const cur = items && i < items.length ? items[i] : null;
  const a = ag.data;
  return (
    <>
      <PageHeader title={t("val.title")} lead={t("val.lead")}>
        <button onClick={start} disabled={busy || !classCode} className="btn btn-primary">
          {items ? <RotateCcw className="h-4 w-4" aria-hidden /> : <Play className="h-4 w-4" aria-hidden />}
          {items ? t("val.restart") : t("val.start")}
        </button>
      </PageHeader>
      {err && <div className="mb-4"><ErrorBlock error={err} /></div>}
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <section className="panel min-h-[380px] p-7" aria-live="polite">
          {!items && <Empty>{t("val.start")}</Empty>}
          {items && !cur && <Empty>{t("val.done")}</Empty>}
          {cur && items && (
            <div>
              <div className="mb-6 flex items-center gap-4">
                <div className="flex flex-1 gap-1" aria-hidden>
                  {items.map((_, k) => <span key={k} className={`h-1.5 flex-1 rounded-full transition-colors duration-300 ${k < i ? "bg-accent" : k === i ? "bg-ink-300" : "bg-ink-100"}`} />)}
                </div>
                <span className="num text-sm font-medium text-ink-700">{t("val.progress", { i: i + 1, n: items.length })}</span>
              </div>
              <h2 className="text-sm text-ink-500">{t("val.reason")}</h2>
              <blockquote key={cur.item_id} className="page-in mt-2 border-l-2 border-ink-900 pl-5 text-[23px] leading-snug tracking-[-0.015em] text-ink-900">
                {cur.reason ? cur.reason : <span className="text-base italic text-ink-500">{t("val.empty")}</span>}
              </blockquote>
              <p className="mt-3 text-sm text-ink-500">{t("val.context", { d: t(`decision.${cur.decision}`), tool: cur.ai_tool_type, task: cur.task_type })}</p>
              <fieldset className="mt-8">
                <legend className="mb-3 font-semibold text-ink-900">{t("val.pick")}</legend>
                <div className="grid gap-2 sm:grid-cols-2 2xl:grid-cols-3">
                  {DOMAINS.map((d, k) => (
                    <button key={d} onClick={() => label(d)} disabled={busy} className={choice}>
                      <span className="h-3 w-3 shrink-0 rounded-[3px]" style={{ background: DOMAIN_COLOR[d] }} aria-hidden />
                      <span className="flex-1 truncate">{dn(d, lang)}</span>
                      <kbd className="rounded-[5px] border border-ink-200 bg-ink-50 px-1.5 font-mono text-xs font-normal text-ink-500">{k + 1}</kbd>
                    </button>
                  ))}
                  <button onClick={() => label("unclear")} disabled={busy} className={`${choice} border-dashed`}>
                    <HelpCircle className="h-4 w-4 shrink-0 text-ink-500" aria-hidden /><span className="flex-1">{t("val.unclear")}</span>
                    <kbd className="rounded-[5px] border border-ink-200 bg-ink-50 px-1.5 font-mono text-xs font-normal text-ink-500">5</kbd>
                  </button>
                </div>
              </fieldset>
            </div>
          )}
        </section>

        <section className="panel p-7" aria-labelledby="agr">
          <SectionTitle id="agr">{t("val.agreement")}</SectionTitle>
          {ag.loading && !a && <Loading />}
          {ag.error && <ErrorBlock error={ag.error} onRetry={ag.retry} />}
          {a && (
            <div>
              <div className="text-sm text-ink-500">{t("val.kappa")}</div>
              <div className="display num mt-1 text-[3.5rem] text-ink-900">{a.kappa == null ? "–" : a.kappa.toFixed(2)}</div>
              {a.kappa != null && (
                <div className="relative mt-4 h-2 rounded-full bg-ink-100" aria-hidden>
                  <div className="h-2 rounded-full bg-accent transition-[width] duration-500" style={{ width: `${Math.max(0, a.kappa) * 100}%` }} />
                  <span className="absolute top-[-4px] h-4 w-[2px] rounded-full bg-warn" style={{ left: `${a.kappa_threshold * 100}%` }} />
                </div>
              )}
              <dl className="mt-6 grid grid-cols-3 gap-px overflow-hidden rounded-sm border border-[color:var(--rule)] bg-[color:var(--rule)] text-sm">
                {[[t("val.raw"), pct(a.raw_agreement, lang)], [t("val.labelled"), a.n_labelled], [t("val.overrides"), a.overrides]].map(([k, v]) => (
                  <div key={String(k)} className="bg-white px-3 py-2.5">
                    <dt className="text-xs text-ink-500">{k}</dt><dd className="num text-xl font-semibold text-ink-900">{v}</dd>
                  </div>
                ))}
              </dl>
              <p className={`mt-6 rounded-sm px-4 py-3 text-[15px] leading-relaxed ${a.status === "below_threshold" ? "border border-[#e2b25c] bg-[#fdf3dc] text-[#3d2804]" : a.status === "ok" ? "border border-[#9fd6bf] bg-[#e4f5ed] text-[#06382a]" : "bg-ground-2/60 text-ink-700"}`}>
                {pick(a.recommendation)}
              </p>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
