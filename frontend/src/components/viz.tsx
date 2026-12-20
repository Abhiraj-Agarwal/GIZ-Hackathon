import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";
import { pct, useI18n } from "../i18n";
import { DOMAIN_COLOR, DOMAIN_TINT, useAppState, useDomainName } from "../state";
import { isSuppressed, type ClassSummary, type CountCell, type Domain, type DomainAgg, type TransparencyLabel } from "../types";
import { CountValue, InControl, Interp, SuppressedMark, Tip } from "./ui";

/** Decision is not a domain, so it gets a neutral ink ramp, never a domain hue. */
const DECISION_SHADE = { accept: "#2e3343", change: "#7d879b", reject: "#b9c4d0" } as const;
type Dec = keyof typeof DECISION_SHADE;

export function weekLabel(w: string, lang: "de" | "en") {
  const [y, n] = w.split("-W");
  return lang === "de" ? `KW ${Number(n)} · ${y}` : `Week ${Number(n)} · ${y}`;
}

export function Swatch({ d, size = "h-2.5 w-2.5" }: { d: Domain; size?: string }) {
  return <span className={`inline-block shrink-0 rounded-[3px] ${size}`} style={{ background: DOMAIN_COLOR[d] }} aria-hidden />;
}

/** Stacked decision-mix bar: 2px surface gaps between segments, every count printed in the legend. */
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
        <ul className="mt-2.5 flex flex-wrap gap-x-3.5 gap-y-1 text-xs text-ink-500">
          {decs.map((d) => (
            <li key={d} className="flex items-center gap-1.5">
              <span className="inline-block h-2 w-2 rounded-[2px]" style={{ background: DECISION_SHADE[d] }} aria-hidden />
              {t(`decision.${d}`)} <CountValue cell={mix[d]} className="font-semibold text-ink-900" />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** One domain as one row: name, a share bar, the count, and the decision split as a single muted line. */
export function DomainRow({ code, agg, onOpen, active }: { code: Domain; agg: DomainAgg; onOpen: () => void; active: boolean }) {
  const { t, lang } = useI18n();
  const name = useDomainName()(code, lang);
  const count = agg.count;
  const share = !isSuppressed(count) ? count.share : null;
  const mix = agg.decision_mix;
  return (
    // Name comes from the visible content (WCAG 2.5.3), led by a screen-reader-only "Details for".
    <InControl.Provider value>
    <button type="button" onClick={onOpen} aria-haspopup="dialog" aria-expanded={active}
      className={`row-link -mx-3 grid w-[calc(100%+1.5rem)] grid-cols-[1fr_auto] items-center gap-x-6 gap-y-2 px-3 py-3 text-left sm:grid-cols-[12rem_1fr_6rem] ${active ? "bg-accent-50" : ""}`}>
      <span className="flex items-center gap-2.5 font-medium text-ink-900"><Swatch d={code} /><span className="sr-only">{t("ov.openDomainSr")} </span>{name}</span>
      <span className="col-span-2 row-start-2 h-2 rounded-full bg-ink-100 sm:col-span-1 sm:row-start-auto" aria-hidden>
        {isSuppressed(count) ? <span className="hatch block h-2 w-full rounded-full" /> :
          <span className="block h-2 rounded-full" style={{ width: `${(share ?? 0) * 100}%`, background: DOMAIN_COLOR[code] }} />}
      </span>
      <span className="num text-right text-ink-900">
        {isSuppressed(count) ? <SuppressedMark /> : count.n}
        {share != null && <span className="ml-1.5 text-[13px] text-ink-500">{pct(share, lang)}</span>}
      </span>
      <span className="col-span-2 text-[13px] text-ink-500 sm:col-start-2 sm:col-span-2 sm:-mt-1">
        <Interp text={t("cls.decisions")} values={{
          a: <CountValue cell={mix.accept} className="text-ink-900" />,
          b: <CountValue cell={mix.change} className="text-ink-900" />,
          c: <CountValue cell={mix.reject} className="text-ink-900" />,
        }} />
      </span>
    </button>
    </InControl.Provider>
  );
}

/** The 19-cell competence strip: one row grouped by domain; hidden cells use the squared-paper texture. */
export function CompetenceStrip({ strip, selected }: { strip: ClassSummary["competence_strip"]; selected?: Domain | null }) {
  const { t, lang } = useI18n();
  const { competences, health } = useAppState();
  const k = health?.k_min_group ?? 5;
  const max = Math.max(1, ...strip.map((c) => ("n" in c ? c.n : 0)));
  const groups: Domain[] = ["ENG", "CRE", "MAN", "SHA"];
  const dn = useDomainName();
  return (
    <div className="pt-1">
      <div className="flex flex-col gap-6 sm:flex-row sm:gap-5">
        {groups.map((g) => (
          <div key={g} className={`flex flex-col transition-opacity duration-200 sm:[flex:var(--n)] ${selected && selected !== g ? "opacity-35" : ""}`}
            style={{ ["--n" as string]: strip.filter((c) => c.domain === g).length }}>
            <div className="mb-2 flex items-center gap-1.5 text-xs font-medium text-ink-700">
              <Swatch d={g} size="h-2 w-2" />{dn(g, lang)}
            </div>
            <div className="flex gap-[3px]">
              {strip.filter((c) => c.domain === g).map((c) => {
                const comp = competences.find((x) => x.id === c.competence_id);
                const label = comp ? (lang === "de" ? comp.short_de : comp.short_en) : c.competence_id;
                const hidden = "suppressed" in c;
                const n = "n" in c ? c.n : 0;
                const tip = t("common.suppressedTip", { k });
                return (
                  <div key={c.competence_id} tabIndex={0} role="img" title={`${c.competence_id} ${label}`} aria-label={`${c.competence_id} ${label}: ${hidden ? t("common.suppressed") : n}`}
                    className="group/tip relative flex-1 rounded-[5px]">
                    <div className={`flex h-16 items-end overflow-hidden ${hidden ? "kariert rounded-[5px] border border-[color:var(--rule)]" : "border-b border-ink-300"}`}>
                      {!hidden && n > 0 && (
                        <div className="w-full rounded-t-[3px]" style={{ height: `${Math.max(10, (n / max) * 100)}%`, background: DOMAIN_COLOR[g] }} />
                      )}
                    </div>
                    <div className="mt-1.5 text-center font-mono text-[11px] leading-tight text-ink-500">{c.competence_id.split("-")[1]}</div>
                    <div className="num text-center text-xs font-semibold text-ink-900">{hidden ? "·" : n}</div>
                    <Tip w="w-52"><strong className="font-semibold">{c.competence_id}</strong> {label}<br />{hidden ? tip : `${n} ${lang === "de" ? "Einträge" : "logs"}`}</Tip>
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

export function Drawer({ open, onClose, title, children, domain }: { open: boolean; onClose: () => void; title: string; children: React.ReactNode; domain?: Domain | null }) {
  const { t } = useI18n();
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    // The page behind the dialog goes inert: no focus, no clicks, hidden from screen readers.
    const root = document.getElementById("root");
    root?.setAttribute("inert", "");
    ref.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { onClose(); return; }
      if (e.key !== "Tab" || !ref.current) return;
      // Keep Tab inside the dialog: wrap from the last control to the first and back.
      const els = [...ref.current.querySelectorAll<HTMLElement>('a[href], button:not([disabled]), [tabindex="0"], select, input')];
      if (!els.length) return;
      const first = els[0], last = els[els.length - 1];
      if (e.shiftKey && (document.activeElement === first || document.activeElement === ref.current)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    };
    window.addEventListener("keydown", onKey);
    return () => { window.removeEventListener("keydown", onKey); root?.removeAttribute("inert"); prev?.focus(); };
  }, [open, onClose]);
  if (!open) return null;
  return createPortal(
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label={title}>
      <div className="scrim-in absolute inset-0 bg-ink-900/30" onClick={onClose} />
      <div ref={ref} tabIndex={-1} className="drawer-in absolute right-0 top-0 flex h-full w-full max-w-[540px] flex-col bg-paper shadow-2xl outline-none sm:rounded-l-lg">
        <div className="flex items-center gap-3 border-b border-[color:var(--rule)] px-6 py-5">
          {domain && <Swatch d={domain} size="h-3.5 w-3.5" />}
          <h2 className="text-[21px] font-semibold tracking-[-0.02em] text-ink-900">{title}</h2>
          <button onClick={onClose} className="btn btn-secondary btn-sm ml-auto w-9 px-0" aria-label={t("common.close")}>
            <X className="h-[18px] w-[18px]" aria-hidden />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-6 py-6">{children}</div>
      </div>
    </div>,
    document.body,
  );
}

export function DomainDetails({ code, agg, label }: { code: Domain; agg: DomainAgg; label: TransparencyLabel }) {
  const { t, lang } = useI18n();
  const { competences, health } = useAppState();
  const k = health?.k_min_group ?? 5;
  const comps = competences.filter((c) => c.domain === code);
  const max = Math.max(1, ...Object.values(agg.competences).map((c) => (isSuppressed(c) ? 0 : c.n)));
  return (
    <div className="space-y-8">
      <section>
        <h3 className="mb-3 font-semibold text-ink-900">{t("dr.competences")}</h3>
        <ul className="space-y-3">
          {comps.map((c) => {
            const cell = agg.competences[c.id];
            const n = cell && !isSuppressed(cell) ? cell.n : 0;
            return (
              <li key={c.id}>
                <div className="flex items-baseline gap-2 text-sm">
                  <span className="w-12 shrink-0 font-mono text-xs text-ink-500">{c.id}</span>
                  <span className="flex-1 text-ink-900">{lang === "de" ? c.text_de : c.text_en}</span>
                  <CountValue cell={cell} className="font-semibold" />
                </div>
                <div className="ml-14 mt-1.5 h-1.5 rounded-full bg-ink-100" aria-hidden>
                  <div className="h-1.5 rounded-full" style={{ width: `${(n / max) * 100}%`, background: DOMAIN_COLOR[code] }} />
                </div>
              </li>
            );
          })}
        </ul>
      </section>
      <section>
        <h3 className="mb-3 font-semibold text-ink-900">{t("dr.decisions")}</h3>
        <DecisionBar mix={agg.decision_mix} />
      </section>
      <section>
        <h3 className="font-semibold text-ink-900">{t("dr.themes")}</h3>
        <p className="mb-3 mt-0.5 text-xs text-ink-500">{t("dr.themesHint")}</p>
        {agg.top_themes.length === 0 ? <p className="text-sm text-ink-500">{t("dr.noThemes", { k })}</p> : (
          <ul className="flex flex-wrap gap-2">
            {agg.top_themes.map((th) => (
              <li key={th.theme} className="chip h-8 px-3 text-sm" style={{ background: DOMAIN_TINT[code] }}>
                {lang === "de" ? th.label_de : th.label_en} <span className="num font-semibold">{th.n}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
      <section>
        <h3 className="mb-3 font-semibold text-ink-900">{t("dr.label")}</h3>
        <TransparencyCard label={label} compact />
      </section>
    </div>
  );
}

/** The transparency label, laid out like a packaging label: heavy rules, plain rows, nothing hidden. */
export function TransparencyCard({ label, compact = false }: { label: TransparencyLabel; compact?: boolean }) {
  const { t, lang, pick } = useI18n();
  const rows: [string, React.ReactNode][] = [
    [t("tr.automated"), t("tr.yes")],
    [t("tr.method"), pick(label.method_summary)],
    [t("tr.intended"), pick(label.intended_use)],
    [t("tr.prohibited"), <strong key="p" className="font-semibold text-bad">{pick(label.prohibited_uses)}</strong>],
    [t("tr.oversight"), pick(label.human_oversight)],
    [t("tr.notUsed"), pick(label.inputs_not_used)],
  ];
  if (!compact) {
    rows.push(
      [t("tr.model"), <span key="m" className="break-all font-mono text-[13px]">{label.model_version}</span>],
      [t("tr.training"), pick(label.training_data)],
      [t("tr.inputs"), <span key="i" className="font-mono text-[13px]">{label.inputs_used.join(", ")}</span>],
      [t("tr.status"), <span key="s" className="font-mono text-[13px]">{label.output_status}</span>],
      [t("tr.band"), <span key="b" className="font-mono text-[13px]">{label.confidence_band}</span>],
      [t("tr.framework"), <a key="f" className="underline decoration-ink-300 underline-offset-[3px] hover:decoration-ink-900" href={label.framework_ref.url}>{label.framework_ref.name}</a>],
    );
  }
  return (
    <div className="overflow-hidden rounded-md border border-[color:var(--rule)]">
      <div className="flex items-baseline justify-between gap-3 border-b border-[color:var(--rule)] px-5 py-3">
        <span className="text-[19px] font-semibold leading-tight tracking-[-0.015em] text-ink-900">{label.system_name.split(" / ")[lang === "de" ? 0 : 1] ?? label.system_name}</span>
        <span className="font-mono text-xs text-ink-500">{label.label_version}</span>
      </div>
      <dl className="divide-y divide-[color:var(--rule)] text-sm">
        {rows.map(([k, v]) => (
          <div key={k} className="grid gap-1 px-5 py-2.5 sm:grid-cols-[10rem_1fr] sm:gap-4">
            <dt className="font-semibold text-ink-700">{k}</dt><dd className="leading-relaxed text-ink-900">{v}</dd>
          </div>
        ))}
      </dl>
      {!compact && (
        <div className="grid gap-6 border-t border-[color:var(--rule)] px-5 py-5 text-sm md:grid-cols-2">
          <div>
            <h4 className="mb-2 font-semibold">{t("tr.limits")}</h4>
            <ul className="list-disc space-y-1.5 pl-5 leading-relaxed text-ink-700 marker:text-ink-300">{label.known_limitations[lang].map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
          <div>
            <h4 className="mb-2 font-semibold">{t("tr.regulatory")}</h4>
            <ul className="list-disc space-y-1.5 pl-5 leading-relaxed text-ink-700 marker:text-ink-300">{label.regulatory_notes[lang].map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        </div>
      )}
      <div className="border-t border-ink-200 px-5 py-2 text-xs text-ink-500">{t("tr.generated")}: <span className="font-mono">{label.generated_at}</span></div>
    </div>
  );
}
