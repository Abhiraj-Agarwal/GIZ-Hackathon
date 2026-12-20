import { Component, createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { AlertTriangle, Loader2, RotateCcw } from "lucide-react";
import { ApiError } from "../api";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import { isSuppressed, type CountCell, type RateCell } from "../types";

/** Small async hook with loading / error / retry. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(fn, deps);
  useEffect(() => {
    let alive = true;
    setLoading(true); setError(null);
    run().then((d) => { if (alive) { setData(d); setLoading(false); } })
      .catch((e) => { if (alive) { setError(e); setLoading(false); } });
    return () => { alive = false; };
  }, [run, tick]);
  return { data, error, loading, retry: () => setTick((t) => t + 1), setData };
}

/** With a label: a spinner line for a running action. Without: grey bars in the space the content will take. */
export function Loading({ label, h = "h-32" }: { label?: string; h?: string }) {
  const { t } = useI18n();
  if (label) {
    return (
      <div className={`flex items-center gap-2 text-ink-500 ${h}`} role="status" aria-live="polite">
        <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> {label}
      </div>
    );
  }
  return (
    <div className={`overflow-hidden ${h}`} role="status" aria-live="polite">
      <span className="sr-only">{t("common.loading")}</span>
      <div className="space-y-3.5" aria-hidden>
        {["w-2/5", "w-11/12", "w-4/5", "w-3/5", "w-10/12", "w-1/2"].map((w, i) => <div key={i} className={`skel h-3.5 ${w}`} />)}
      </div>
    </div>
  );
}

/** Catches a render error in one page so the header, tabs and other pages keep working. */
export class PageBoundary extends Component<{ children: ReactNode; title: string; action: string }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div role="alert" className="py-10">
        <p className="text-[18px] text-ink-900">{this.props.title}</p>
        <p className="mt-1 font-mono text-xs text-ink-500">{this.state.error.message}</p>
        <button onClick={() => window.location.reload()} className="btn btn-secondary mt-5">
          <RotateCcw className="h-4 w-4" aria-hidden /> {this.props.action}
        </button>
      </div>
    );
  }
}

export function ErrorBlock({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  const { t } = useI18n();
  const msg = error instanceof ApiError && error.status === 0 ? t("common.network") : t("common.error", { msg: error.message });
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-md border border-[#e7b9b4] bg-[#fbefed] px-4 py-3 text-sm text-[#5c1512]">
      <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden />
      <span>{msg}</span>
      {onRetry && (
        <button onClick={onRetry} className="btn btn-secondary btn-sm ml-auto">
          <RotateCcw className="h-3.5 w-3.5" aria-hidden /> {t("common.retry")}
        </button>
      )}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="py-6 text-ink-500">{children}</div>;
}

/** Secondary detail, closed by default: one teal line with a +/– marker. */
export function More({ label, children, className = "" }: { label: ReactNode; children: ReactNode; className?: string }) {
  // Children mount on first open, so charts measure their real width.
  const [seen, setSeen] = useState(false);
  return (
    <details className={`more border-t border-[color:var(--rule)] ${className}`} onToggle={(e) => { if ((e.target as HTMLDetailsElement).open) setSeen(true); }}>
      <summary className="flex min-h-[52px] cursor-pointer list-none items-center gap-2.5 font-semibold text-accent [&::-webkit-details-marker]:hidden">
        <span className="more-mark w-[1ch] font-mono" aria-hidden />{label}
      </summary>
      <div className="pb-8 pt-3">{seen ? children : null}</div>
    </details>
  );
}

/** A translated sentence with React nodes in its {placeholders}. */
export function Interp({ text, values }: { text: string; values: Record<string, ReactNode> }) {
  const parts = text.split(/(\{\w+\})/);
  return <>{parts.map((p, i) => { const m = p.match(/^\{(\w+)\}$/); return <span key={i}>{m && m[1] in values ? values[m[1]] : p}</span>; })}</>;
}

/**
 * Set by a control (a button or link) around its content. Inside one, a hidden-cell mark must not be a
 * second focusable control (nested interactive content is invalid), so it renders as plain text instead.
 */
export const InControl = createContext(false);

/** Hidden-for-privacy marker: a plain dashed chip (no texture behind the text); alone it is a small button whose tooltip also opens on keyboard focus. */
export function SuppressedMark({ className = "", label }: { className?: string; label?: string }) {
  const { t } = useI18n();
  const { health } = useAppState();
  const inControl = useContext(InControl);
  const k = health?.k_min_group ?? 5;
  const tip = t("common.suppressedTip", { k });
  const visible = label ?? `< ${k}`;
  const cls = `relative inline-flex items-center whitespace-nowrap rounded-[5px] hidden-chip px-1.5 py-px text-xs font-semibold text-ink-900 ${className}`;
  if (inControl) {
    return <span className={cls}><span aria-hidden>{visible}</span><span className="sr-only">{t("common.suppressedSr", { k })}</span></span>;
  }
  return (
    // The name starts with the visible "< 5" (WCAG 2.5.3) and carries the full explanation.
    <button type="button" aria-label={`${visible} – ${tip}`} className={`group/tip cursor-help ${cls}`}>
      <span aria-hidden>{visible}</span>
      <Tip>{tip}</Tip>
    </button>
  );
}

/** Dark tooltip bubble, shown on hover and on keyboard focus of the parent `.group/tip`. */
export function Tip({ children, w = "w-56", id }: { children: ReactNode; w?: string; id?: string }) {
  return (
    <span role="tooltip" id={id} className={`pointer-events-none absolute bottom-full left-1/2 z-30 mb-2 hidden -translate-x-1/2 whitespace-normal rounded-sm bg-ink-900 px-2.5 py-1.5 text-left text-xs font-normal leading-snug text-white shadow-lg group-hover/tip:block group-focus/tip:block ${w}`}>
      {children}
    </span>
  );
}

export function CountValue({ cell, className = "", chipClass = "" }: { cell: CountCell | undefined; className?: string; chipClass?: string }) {
  if (!cell) return <span className={className}>–</span>;
  if (isSuppressed(cell)) return <SuppressedMark className={`${className} ${chipClass}`} />;
  return <span className={`num ${className}`}>{cell.n}</span>;
}

export function RateValue({ cell, className = "", chipClass = "" }: { cell: RateCell | undefined; className?: string; chipClass?: string }) {
  const { lang } = useI18n();
  if (!cell) return <span>–</span>;
  if (isSuppressed(cell)) return <SuppressedMark className={`${className} ${chipClass}`} />;
  return <span className={`num ${className}`}>{new Intl.NumberFormat(lang === "de" ? "de-DE" : "en-GB", { style: "percent", maximumFractionDigits: 0 }).format(cell.value)}</span>;
}

export function SectionTitle({ children, hint, id, action }: { children: ReactNode; hint?: ReactNode; id?: string; action?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-start justify-between gap-x-4 gap-y-1">
      <div className="min-w-0">
        <h2 id={id} className="text-[20px] font-semibold leading-snug tracking-[-0.015em] text-ink-900">{children}</h2>
        {hint && <p className="mt-1 max-w-prose text-sm leading-relaxed text-ink-500">{hint}</p>}
      </div>
      {action}
    </div>
  );
}

export function PageHeader({ title, lead, children }: { title: string; lead?: ReactNode; children?: ReactNode }) {
  const { t } = useI18n();
  // Each page names itself in the browser tab and history (WCAG 2.4.2).
  useEffect(() => { document.title = `${title} · ${t("app.short")}`; }, [title, t]);
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
      <div className="min-w-0">
        <h1 className="display text-[2rem] font-normal text-ink-900 sm:text-[2.5rem]">{title}</h1>
        {lead && <div className="mt-3 max-w-[64ch] text-[17px] leading-relaxed text-ink-500">{lead}</div>}
      </div>
      {children}
    </header>
  );
}

/** A big tabular number with its label underneath — the one stat treatment used across pages. */
export function Stat({ label, children, foot, className = "" }: { label: ReactNode; children: ReactNode; foot?: ReactNode; className?: string }) {
  return (
    <div className={className}>
      <div className="num text-[2rem] leading-none tracking-[-0.02em] text-ink-900">{children}</div>
      <div className="mt-2 text-sm leading-snug text-ink-500">{label}</div>
      {foot && <div className="mt-2">{foot}</div>}
    </div>
  );
}

/**
 * Horizontal count bars: neutral ink, the value printed at the end; a hidden row keeps an empty track and the "< 5" chip.
 * `accent` marks the one row to look at in teal; `max` shares one scale across several lists.
 */
export function HBars({ rows, labelW = "10.5rem", barW = "1fr", max, accent }: {
  rows: { key: string; label: string; cell: CountCell }[]; labelW?: string; barW?: string; max?: number; accent?: string;
}) {
  const top = max ?? Math.max(1, ...rows.map((r) => (isSuppressed(r.cell) ? 0 : r.cell.n)));
  return (
    <ul className="space-y-3">
      {rows.map((r) => (
        <li key={r.key} className="grid items-center gap-3 text-sm" style={{ gridTemplateColumns: `${labelW} ${barW} 3rem` }}>
          <span className={r.key === accent ? "font-semibold text-accent" : "text-ink-700"}>{r.label}</span>
          <span className="h-2 rounded-full bg-ink-100">
            {!isSuppressed(r.cell) && <span className={`block h-2 rounded-full ${r.key === accent ? "bg-accent" : "bg-ink-700"}`} style={{ width: `${(r.cell.n / top) * 100}%` }} />}
          </span>
          <CountValue cell={r.cell} className={`text-right font-semibold ${r.key === accent ? "text-accent" : "text-ink-900"}`} />
        </li>
      ))}
    </ul>
  );
}
