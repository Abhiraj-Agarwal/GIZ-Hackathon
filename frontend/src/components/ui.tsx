import { useCallback, useEffect, useState, type ReactNode } from "react";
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

export function Loading({ label, h = "h-32" }: { label?: string; h?: string }) {
  const { t } = useI18n();
  return (
    <div className={`flex items-center gap-2 text-ink-500 ${h}`} role="status" aria-live="polite">
      <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> {label ?? t("common.loading")}
    </div>
  );
}

export function ErrorBlock({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  const { t } = useI18n();
  const msg = error instanceof ApiError && error.status === 0 ? t("common.network") : t("common.error", { msg: error.message });
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
      <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden />
      <span>{msg}</span>
      {onRetry && (
        <button onClick={onRetry} className="inline-flex items-center gap-1 rounded-md border border-red-300 bg-white px-2 py-1 font-bold hover:bg-red-100">
          <RotateCcw className="h-3.5 w-3.5" aria-hidden /> {t("common.retry")}
        </button>
      )}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="kariert rounded-lg border border-dashed border-ink-200 px-4 py-8 text-center text-ink-500">{children}</div>;
}

/** Hidden-for-privacy marker: hatched, with a tooltip that also works on keyboard focus. */
export function SuppressedMark({ className = "", label }: { className?: string; label?: string }) {
  const { t } = useI18n();
  const { health } = useAppState();
  const k = health?.k_min_group ?? 5;
  const tip = t("common.suppressedTip", { k });
  return (
    <span tabIndex={0} title={tip} aria-label={tip}
      className={`group/tip relative inline-flex items-center whitespace-nowrap rounded-[4px] hatch px-1.5 text-xs font-bold text-ink-700 ${className}`}>
      <span aria-hidden>{label ?? `< ${k}`}</span>
      <span role="tooltip" className="pointer-events-none absolute whitespace-normal text-left font-normal bottom-full left-1/2 z-30 mb-1.5 hidden w-56 -translate-x-1/2 rounded-md bg-ink-900 px-2.5 py-1.5 text-xs leading-snug text-white shadow-lg group-hover/tip:block group-focus/tip:block">
        {tip}
      </span>
    </span>
  );
}

export function CountValue({ cell, className = "" }: { cell: CountCell | undefined; className?: string }) {
  if (!cell) return <span className={className}>–</span>;
  if (isSuppressed(cell)) return <SuppressedMark className={className} />;
  return <span className={`num ${className}`}>{cell.n}</span>;
}

export function RateValue({ cell, className = "" }: { cell: RateCell | undefined; className?: string }) {
  const { lang } = useI18n();
  if (!cell) return <span>–</span>;
  if (isSuppressed(cell)) return <SuppressedMark className={className} />;
  return <span className={`num ${className}`}>{new Intl.NumberFormat(lang === "de" ? "de-DE" : "en-GB", { style: "percent", maximumFractionDigits: 0 }).format(cell.value)}</span>;
}

export function SectionTitle({ children, hint, id }: { children: ReactNode; hint?: ReactNode; id?: string }) {
  return (
    <div className="mb-3">
      <h2 id={id} className="text-lg font-bold text-ink-900">{children}</h2>
      {hint && <p className="mt-0.5 max-w-prose text-sm text-ink-500">{hint}</p>}
    </div>
  );
}

export function PageHeader({ title, lead, children }: { title: string; lead?: ReactNode; children?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-[1.75rem] font-bold leading-tight tracking-[-0.01em] text-ink-900">{title}</h1>
        {lead && <p className="mt-1 max-w-prose text-ink-500">{lead}</p>}
      </div>
      {children}
    </header>
  );
}
