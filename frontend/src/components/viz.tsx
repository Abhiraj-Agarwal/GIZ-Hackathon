import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { Ban, BookOpen, Check, ChevronRight, Cpu, Scale, ShieldCheck, Target, TriangleAlert, UserCheck, X } from "lucide-react";
import { pct, useI18n } from "../i18n";
import { DATA_INK, useAppState, useDomainName } from "../state";
import { isSuppressed, type ClassSummary, type CountCell, type Domain, type DomainAgg, type TransparencyLabel } from "../types";
import { CountValue, HBars, InControl, SuppressedMark } from "./ui";

/** Decision is not a domain, so it gets a neutral ink ramp, never a domain hue. */
const DECISION_SHADE = { accept: "#2e3343", change: "#7d879b", reject: "#b9c4d0" } as const;
type Dec = keyof typeof DECISION_SHADE;

export function weekLabel(w: string, lang: "de" | "en") {
  const [y, n] = w.split("-W");
  return lang === "de" ? `KW ${Number(n)} · ${y}` : `Week ${Number(n)} · ${y}`;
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
  return (
    // Name comes from the visible content (WCAG 2.5.3), led by a screen-reader-only "Details for".
    <InControl.Provider value>
    <button type="button" onClick={onOpen} aria-haspopup="dialog" aria-expanded={active}
      className={`row-link -mx-3 grid w-[calc(100%+1.5rem)] grid-cols-[1fr_auto_1rem] items-center gap-x-6 gap-y-2 px-3 py-3.5 text-left sm:grid-cols-[12rem_1fr_6rem_1rem] ${active ? "bg-accent-50" : ""}`}>
      <span className="font-medium text-ink-900"><span className="sr-only">{t("ov.openDomainSr")} </span>{name}</span>
      <span className="col-span-3 row-start-2 h-2 rounded-full bg-ink-100 sm:col-span-1 sm:row-start-auto" aria-hidden>
        {isSuppressed(count) ? <span className="hatch block h-2 w-full rounded-full" /> :
          <span className="block h-2 rounded-full" style={{ width: `${(share ?? 0) * 100}%`, background: DATA_INK }} />}
      </span>
      <span className="num text-right text-ink-900">
        {isSuppressed(count) ? <SuppressedMark /> : count.n}
        {share != null && <span className="ml-1.5 text-[14px] text-ink-500">{pct(share, lang)}</span>}
      </span>
      <ChevronRight className="h-4 w-4 text-ink-300" aria-hidden />
    </button>
    </InControl.Provider>
  );
}

/**
 * The 19 competences as four small bar lists, one per domain, in the same bar style as every other list.
 * Each row is named in words; a hidden cell shows the same "< 5" chip used everywhere.
 */
export function CompetenceBars({ strip }: { strip: ClassSummary["competence_strip"] }) {
  const { lang } = useI18n();
  const { competences } = useAppState();
  const dn = useDomainName();
  const groups: Domain[] = ["ENG", "CRE", "MAN", "SHA"];
  // One scale across all four lists, so bars compare between domains too.
  const max = Math.max(1, ...strip.map((c) => ("n" in c ? c.n : 0)));
  return (
    <div className="grid gap-x-12 gap-y-8 md:grid-cols-2">
      {groups.map((g) => (
        <div key={g}>
          <h3 className="mb-3 text-[16px] font-semibold text-ink-900">{dn(g, lang)}</h3>
          <HBars max={max} labelW="minmax(0,1fr)" barW="7rem" rows={strip.filter((c) => c.domain === g).map((c) => {
            const comp = competences.find((x) => x.id === c.competence_id);
            const name = comp ? (lang === "de" ? comp.short_de : comp.short_en) : c.competence_id;
            return { key: c.competence_id, label: name, cell: ("suppressed" in c ? { suppressed: true } : { n: c.n }) as CountCell };
          })} />
        </div>
      ))}
    </div>
  );
}

export function Drawer({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: React.ReactNode }) {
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
          <h2 className="text-[22px] font-semibold tracking-[-0.02em] text-ink-900">{title}</h2>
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

export function DomainDetails({ code, agg }: { code: Domain; agg: DomainAgg }) {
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
                  <div className="h-1.5 rounded-full" style={{ width: `${(n / max) * 100}%`, background: DATA_INK }} />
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
              <li key={th.theme} className="chip h-8 px-3 text-sm">
                {lang === "de" ? th.label_de : th.label_en} <span className="num font-semibold">{th.n}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
      <p className="flex items-center gap-2 border-t border-[color:var(--rule)] pt-4 text-[14px] text-ink-500">
        <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-accent" aria-hidden />{t("banner")}
      </p>
    </div>
  );
}

/** Field names of the inputs, in words. */
const INPUT_WORDS: Record<string, { en: string; de: string }> = {
  decision: { en: "decision", de: "Entscheidung" },
  reason: { en: "reason", de: "Begründung" },
  verification_actions: { en: "how they checked", de: "Art der Prüfung" },
  decision_time_bucket: { en: "time taken", de: "benötigte Zeit" },
  self_confidence: { en: "self-confidence", de: "Selbstsicherheit" },
  ai_tool_type: { en: "AI tool type", de: "Art des KI-Werkzeugs" },
  task_type: { en: "task type", de: "Aufgabentyp" },
  edit_ratio: { en: "how much was edited", de: "Anteil der Änderungen" },
};

/** "no names, no pupil identifiers, …" → ["names", "pupil identifiers", …] for the chips. */
function splitNever(text: string) {
  return text.split(/,\s*/).map((x) => x.replace(/^(no|keine|kein)\s+/i, "").trim()).filter(Boolean);
}

function Tile({ icon: Icon, title, children }: { icon: typeof Cpu; title: string; children: React.ReactNode }) {
  return (
    <div className="flex gap-3.5 rounded-md bg-ink-50 p-4">
      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-accent-50 text-accent" aria-hidden><Icon className="h-[18px] w-[18px]" /></span>
      <div className="min-w-0">
        <h4 className="text-[15px] font-semibold text-ink-900">{title}</h4>
        <p className="mt-1 text-[15px] leading-relaxed text-ink-700">{children}</p>
      </div>
    </div>
  );
}

/**
 * The transparency label as a scorecard: a header with the system and its version, three icon tiles
 * (how it decides, what it is for, who stays in charge), one red "never" line, and the inputs as chips.
 */
export function TransparencyCard({ label }: { label: TransparencyLabel }) {
  const { t, lang, pick } = useI18n();
  const name = label.system_name.split(" / ")[lang === "de" ? 0 : 1] ?? label.system_name;
  return (
    <div className="overflow-hidden rounded-lg border border-[color:var(--rule)] bg-paper">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-[color:var(--rule)] px-5 py-4">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-md bg-accent text-white" aria-hidden><ShieldCheck className="h-6 w-6" /></span>
        <div className="min-w-0 flex-1">
          <div className="text-[20px] font-semibold leading-tight tracking-[-0.015em] text-ink-900">{name}</div>
          <div className="mt-0.5 text-sm text-ink-500">{t("tr.kicker")}</div>
        </div>
        <span className="chip bg-accent-50 text-accent"><Check className="h-3.5 w-3.5" aria-hidden />{t("tr.automated")}: {t("tr.yes")}</span>
        <span className="chip font-mono">{label.label_version}</span>
      </div>
      <div className="grid gap-3 p-5 md:grid-cols-3">
        <Tile icon={Cpu} title={t("tr.method")}>{pick(label.method_summary)}</Tile>
        <Tile icon={Target} title={t("tr.intended")}>{pick(label.intended_use)}</Tile>
        <Tile icon={UserCheck} title={t("tr.oversight")}>{pick(label.human_oversight)}</Tile>
      </div>
      <div className="mx-5 flex gap-3 rounded-md border border-[#e7b9b4] bg-[#fbefed] px-4 py-3 text-[#5c1512]">
        <Ban className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
        <p className="text-[15px] leading-relaxed"><strong className="font-semibold">{t("tr.prohibited")}:</strong> {pick(label.prohibited_uses)}</p>
      </div>
      <div className="grid gap-5 p-5 md:grid-cols-2">
        <div>
          <h4 className="mb-2.5 text-sm font-semibold text-ink-700">{t("tr.inputs")}</h4>
          <ul className="flex flex-wrap gap-2">
            {label.inputs_used.map((x) => (
              <li key={x} className="chip bg-accent-50 text-ink-900"><Check className="h-3.5 w-3.5 text-accent" aria-hidden />{INPUT_WORDS[x]?.[lang] ?? x}</li>
            ))}
          </ul>
        </div>
        <div>
          <h4 className="mb-2.5 text-sm font-semibold text-ink-700">{t("tr.notUsed")}</h4>
          <ul className="flex flex-wrap gap-2">
            {splitNever(pick(label.inputs_not_used)).map((x) => (
              <li key={x} className="chip"><X className="h-3.5 w-3.5 text-ink-500" aria-hidden />{x}</li>
            ))}
          </ul>
        </div>
      </div>
      <div className="border-t border-[color:var(--rule)] px-5 py-2.5 text-xs text-ink-500">{t("tr.generated")}: <span className="font-mono">{label.generated_at}</span></div>
    </div>
  );
}

/** The rest of the label, behind "More": technical facts as small spec tiles, then limits and legal notes as two short lists. */
export function TransparencyDetails({ label }: { label: TransparencyLabel }) {
  const { t, lang, pick } = useI18n();
  const specs: [string, React.ReactNode][] = [
    [t("tr.model"), <span key="m" className="break-all font-mono text-[14px]">{label.model_version}</span>],
    [t("tr.training"), pick(label.training_data)],
    [t("tr.status"), <span key="s" className="font-mono text-[14px]">{label.output_status}</span>],
    [t("tr.band"), <span key="b" className="font-mono text-[14px]">{label.confidence_band}</span>],
    [t("tr.framework"), <a key="f" className="underline decoration-ink-300 underline-offset-[3px] hover:decoration-ink-900" href={label.framework_ref.url}>{label.framework_ref.name}</a>],
  ];
  const list = (Icon: typeof Cpu, title: string, items: string[]) => (
    <div className="rounded-md border border-[color:var(--rule)] p-5">
      <h4 className="mb-3 flex items-center gap-2 font-semibold text-ink-900"><Icon className="h-[18px] w-[18px] text-accent" aria-hidden />{title}</h4>
      <ul className="space-y-2.5 text-[15px] leading-relaxed text-ink-700">
        {items.map((x) => <li key={x} className="flex gap-2.5"><span className="mt-[0.6em] h-1.5 w-1.5 shrink-0 rounded-full bg-ink-300" aria-hidden />{x}</li>)}
      </ul>
    </div>
  );
  return (
    <div className="space-y-5">
      <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {specs.map(([k, v], i) => (
          <div key={k} className={`rounded-md bg-ink-50 px-4 py-3 ${i === specs.length - 1 ? "lg:col-span-2" : ""}`}>
            <dt className="text-xs font-semibold uppercase tracking-[0.06em] text-ink-500">{k}</dt>
            <dd className="mt-1 text-[15px] leading-snug text-ink-900">{v}</dd>
          </div>
        ))}
      </dl>
      <div className="grid gap-5 lg:grid-cols-2">
        {list(TriangleAlert, t("tr.limits"), label.known_limitations[lang])}
        {list(Scale, t("tr.regulatory"), label.regulatory_notes[lang])}
      </div>
      <p className="flex items-center gap-2 text-sm text-ink-500"><BookOpen className="h-4 w-4 text-accent" aria-hidden />{t("tr.mdHint")}</p>
    </div>
  );
}
