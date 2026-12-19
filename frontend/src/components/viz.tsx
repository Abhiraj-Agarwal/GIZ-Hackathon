import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, DOMAIN_TINT, useAppState, useDomainName } from "../state";
import { isSuppressed, type ClassSummary, type CountCell, type Domain, type DomainAgg, type TransparencyLabel } from "../types";
import { CountValue, SuppressedMark } from "./ui";

const DECISION_SHADE = { accept: "#334155", change: "#7c8696", reject: "#c3c9d2" } as const;
type Dec = keyof typeof DECISION_SHADE;

export function weekLabel(w: string, lang: "de" | "en") {
  const [y, n] = w.split("-W");
  return lang === "de" ? `KW ${Number(n)} · ${y}` : `Week ${Number(n)} · ${y}`;
}

/** Stacked decision-mix bar: neutral ink ramp (decision is not a domain), 2px surface gaps, labelled. */
export function DecisionBar({ mix, compact = false }: { mix: Record<Dec, CountCell>; compact?: boolean }) {
  const { t } = useI18n();
  const decs: Dec[] = ["accept", "change", "reject"];
  const visible = decs.map((d) => ({ d, c: mix[d] })).filter((x) => !isSuppressed(x.c) && (x.c as { n: number }).n > 0);
  const total = visible.reduce((s, x) => s + (x.c as { n: number }).n, 0);
  const hidden = decs.filter((d) => isSuppressed(mix[d]));
  return (
    <div>
      <div className="flex h-2.5 w-full gap-[2px] overflow-hidden rounded-[4px] bg-ink-100" role="img"
        aria-label={decs.map((d) => `${t(`decision.${d}`)}: ${isSuppressed(mix[d]) ? t("common.suppressed") : (mix[d] as { n: number }).n}`).join(", ")}>
        {total > 0 && visible.map(({ d, c }) => (
          <div key={d} style={{ width: `${((c as { n: number }).n / total) * 100}%`, background: DECISION_SHADE[d] }}
            title={`${t(`decision.${d}`)}: ${(c as { n: number }).n}`} />
        ))}
        {total === 0 && hidden.length > 0 && <div className="hatch h-full w-full" />}
      </div>
      {!compact && (
        <ul className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-ink-500">
          {decs.map((d) => (
            <li key={d} className="flex items-center gap-1.5">
              <span className="inline-block h-2 w-2 rounded-[2px]" style={{ background: DECISION_SHADE[d] }} aria-hidden />
              {t(`decision.${d}`)} <CountValue cell={mix[d]} className="font-bold text-ink-700" />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function DomainCard({ code, agg, onOpen, active }: { code: Domain; agg: DomainAgg; onOpen: () => void; active: boolean }) {
  const { t, lang } = useI18n();
  const name = useDomainName()(code, lang);
  const count = agg.count;
  const share = !isSuppressed(count) ? count.share : null;
  return (
    <button onClick={onOpen} aria-label={t("ov.openDomain", { d: name })} aria-expanded={active}
      className={`panel group flex h-full flex-col p-4 text-left transition-[border-color,box-shadow] hover:border-ink-400 ${active ? "border-ink-900 shadow-[0_0_0_1px_#18212f]" : ""}`}>
      <div className="flex items-center gap-2">
        <span className="h-3 w-3 rounded-[3px]" style={{ background: DOMAIN_COLOR[code] }} aria-hidden />
        <span className="font-bold text-ink-900">{name}</span>
        <span className="ml-auto text-xs text-ink-400">{code}</span>
      </div>
      <div className="mt-4 flex items-baseline gap-2">
        {isSuppressed(count) ? <SuppressedMark className="text-sm" /> :
          <span className="num text-[2rem] font-bold leading-none text-ink-900">{count.n}</span>}
        <span className="text-sm text-ink-500">{share != null ? t("common.of", { share: pct(share, lang) }) : ""}</span>
      </div>
      <div className="mt-2 h-1.5 w-full rounded-full bg-ink-100" aria-hidden>
        <div className="h-1.5 rounded-full" style={{ width: `${(share ?? 0) * 100}%`, background: DOMAIN_COLOR[code] }} />
      </div>
      <div className="mt-4"><DecisionBar mix={agg.decision_mix} /></div>
    </button>
  );
}

/** The 19-cell competence strip: one row grouped by domain; hidden cells use the squared-paper texture. */
export function CompetenceStrip({ strip, selected }: { strip: ClassSummary["competence_strip"]; selected?: Domain | null }) {
  const { t, lang } = useI18n();
  const { competences } = useAppState();
  const max = Math.max(1, ...strip.map((c) => ("n" in c ? c.n : 0)));
  const groups: Domain[] = ["ENG", "CRE", "MAN", "SHA"];
  const dn = useDomainName();
  return (
    <div className="overflow-x-auto pb-1">
      <div className="flex min-w-[720px] gap-3">
        {groups.map((g) => (
          <div key={g} className={`flex flex-col transition-opacity ${selected && selected !== g ? "opacity-40" : ""}`}
            style={{ flex: strip.filter((c) => c.domain === g).length }}>
            <div className="mb-1.5 flex items-center gap-1.5 text-xs text-ink-500">
              <span className="h-2 w-2 rounded-[2px]" style={{ background: DOMAIN_COLOR[g] }} aria-hidden />{dn(g, lang)}
            </div>
            <div className="flex gap-[2px]">
              {strip.filter((c) => c.domain === g).map((c) => {
                const comp = competences.find((x) => x.id === c.competence_id);
                const label = comp ? (lang === "de" ? comp.short_de : comp.short_en) : c.competence_id;
                const hidden = "suppressed" in c;
                const n = "n" in c ? c.n : 0;
                const tip = hidden ? t("common.suppressedTip", { k: 5 }) : `${c.competence_id} · ${label}: ${n}`;
                return (
                  <div key={c.competence_id} tabIndex={0} title={`${c.competence_id} ${label}`} aria-label={`${c.competence_id} ${label}: ${hidden ? t("common.suppressed") : n}`}
                    className="group/tip relative flex-1">
                    <div className={`flex h-14 items-end overflow-hidden rounded-[4px] border border-ink-200 ${hidden ? "kariert" : "bg-white"}`}>
                      {!hidden && n > 0 && (
                        <div className="w-full rounded-t-[3px]" style={{ height: `${Math.max(10, (n / max) * 100)}%`, background: DOMAIN_COLOR[g] }} />
                      )}
                    </div>
                    <div className="mt-1 text-center text-[11px] leading-tight text-ink-500">{c.competence_id.split("-")[1]}</div>
                    <div className="num text-center text-xs font-bold text-ink-700">{hidden ? "·" : n}</div>
                    <span role="tooltip" className="pointer-events-none absolute whitespace-normal text-left font-normal bottom-full left-1/2 z-30 mb-1 hidden w-52 -translate-x-1/2 rounded-md bg-ink-900 px-2.5 py-1.5 text-xs leading-snug text-white group-hover/tip:block group-focus/tip:block">
                      <strong>{c.competence_id}</strong> {label}<br />{hidden ? tip : `${n} ${lang === "de" ? "Einträge" : "logs"}`}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function Drawer({ open, onClose, title, children, accent }: { open: boolean; onClose: () => void; title: string; children: React.ReactNode; accent?: string }) {
  const { t } = useI18n();
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    ref.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => { window.removeEventListener("keydown", onKey); prev?.focus(); };
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label={title}>
      <div className="absolute inset-0 bg-ink-900/30" onClick={onClose} />
      <div ref={ref} tabIndex={-1} className="drawer-in absolute right-0 top-0 flex h-full w-full max-w-[520px] flex-col bg-white shadow-2xl outline-none">
        <div className="flex items-center gap-3 border-b border-ink-200 px-6 py-4" style={{ borderTop: `4px solid ${accent ?? "#18212f"}` }}>
          <h2 className="text-xl font-bold text-ink-900">{title}</h2>
          <button onClick={onClose} className="ml-auto rounded-md p-1.5 hover:bg-ink-100" aria-label={t("common.close")}>
            <X className="h-5 w-5" aria-hidden />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-6 py-5">{children}</div>
      </div>
    </div>
  );
}

export function DomainDetails({ code, agg, label }: { code: Domain; agg: DomainAgg; label: TransparencyLabel }) {
  const { t, lang } = useI18n();
  const { competences, health } = useAppState();
  const k = health?.k_min_group ?? 5;
  const comps = competences.filter((c) => c.domain === code);
  const max = Math.max(1, ...Object.values(agg.competences).map((c) => (isSuppressed(c) ? 0 : c.n)));
  return (
    <div className="space-y-7">
      <section>
        <h3 className="mb-2 font-bold text-ink-900">{t("dr.competences")}</h3>
        <ul className="space-y-2.5">
          {comps.map((c) => {
            const cell = agg.competences[c.id];
            const n = cell && !isSuppressed(cell) ? cell.n : 0;
            return (
              <li key={c.id}>
                <div className="flex items-baseline gap-2 text-sm">
                  <span className="w-12 shrink-0 text-ink-400">{c.id}</span>
                  <span className="flex-1 text-ink-900">{lang === "de" ? c.text_de : c.text_en}</span>
                  <CountValue cell={cell} className="font-bold" />
                </div>
                <div className="ml-14 mt-1 h-1.5 rounded-full bg-ink-100" aria-hidden>
                  <div className="h-1.5 rounded-full" style={{ width: `${(n / max) * 100}%`, background: DOMAIN_COLOR[code] }} />
                </div>
              </li>
            );
          })}
        </ul>
      </section>
      <section>
        <h3 className="mb-2 font-bold text-ink-900">{t("dr.decisions")}</h3>
        <DecisionBar mix={agg.decision_mix} />
      </section>
      <section>
        <h3 className="font-bold text-ink-900">{t("dr.themes")}</h3>
        <p className="mb-2 text-xs text-ink-500">{t("dr.themesHint")}</p>
        {agg.top_themes.length === 0 ? <p className="text-sm text-ink-500">{t("dr.noThemes", { k })}</p> : (
          <ul className="flex flex-wrap gap-2">
            {agg.top_themes.map((th) => (
              <li key={th.theme} className="rounded-full px-3 py-1 text-sm text-ink-900" style={{ background: DOMAIN_TINT[code] }}>
                {lang === "de" ? th.label_de : th.label_en} <span className="num font-bold">{th.n}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
      <section>
        <h3 className="mb-2 font-bold text-ink-900">{t("dr.label")}</h3>
        <TransparencyCard label={label} compact />
      </section>
    </div>
  );
}

export function TransparencyCard({ label, compact = false }: { label: TransparencyLabel; compact?: boolean }) {
  const { t, lang, pick } = useI18n();
  const rows: [string, React.ReactNode][] = [
    [t("tr.automated"), t("tr.yes")],
    [t("tr.method"), pick(label.method_summary)],
    [t("tr.intended"), pick(label.intended_use)],
    [t("tr.prohibited"), <strong key="p" className="text-red-800">{pick(label.prohibited_uses)}</strong>],
    [t("tr.oversight"), pick(label.human_oversight)],
    [t("tr.notUsed"), pick(label.inputs_not_used)],
  ];
  if (!compact) {
    rows.push(
      [t("tr.model"), <span key="m" className="num break-all">{label.model_version}</span>],
      [t("tr.training"), pick(label.training_data)],
      [t("tr.inputs"), label.inputs_used.join(", ")],
      [t("tr.status"), label.output_status],
      [t("tr.band"), label.confidence_band],
      [t("tr.framework"), <a key="f" className="underline decoration-ink-300 underline-offset-2" href={label.framework_ref.url}>{label.framework_ref.name}</a>],
    );
  }
  return (
    <div className="overflow-hidden rounded-[10px] border-2 border-ink-900 bg-white">
      <div className="flex items-baseline justify-between gap-3 border-b-4 border-ink-900 px-4 py-2.5">
        <span className="text-lg font-bold leading-tight text-ink-900">{label.system_name.split(" / ")[lang === "de" ? 0 : 1] ?? label.system_name}</span>
        <span className="text-xs text-ink-500">{label.label_version}</span>
      </div>
      <dl className="divide-y divide-ink-200 text-sm">
        {rows.map(([k, v]) => (
          <div key={k} className="grid grid-cols-[9.5rem_1fr] gap-3 px-4 py-2">
            <dt className="font-bold text-ink-700">{k}</dt><dd className="text-ink-900">{v}</dd>
          </div>
        ))}
      </dl>
      {!compact && (
        <div className="grid gap-5 border-t-4 border-ink-900 px-4 py-4 text-sm md:grid-cols-2">
          <div>
            <h4 className="mb-1.5 font-bold">{t("tr.limits")}</h4>
            <ul className="list-disc space-y-1 pl-5 text-ink-700">{label.known_limitations[lang].map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
          <div>
            <h4 className="mb-1.5 font-bold">{t("tr.regulatory")}</h4>
            <ul className="list-disc space-y-1 pl-5 text-ink-700">{label.regulatory_notes[lang].map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        </div>
      )}
      <div className="border-t border-ink-200 px-4 py-1.5 text-xs text-ink-400">{t("tr.generated")}: {label.generated_at}</div>
    </div>
  );
}
