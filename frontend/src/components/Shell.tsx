import { useEffect, useState, type ReactNode } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { ArrowUpRight, FileUp, Gauge, Languages, LayoutGrid, Lightbulb, Menu, ScrollText, ShieldCheck, UserCheck, Wifi, WifiOff, X } from "lucide-react";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import { weekLabel } from "./viz";

const NAV = [
  { to: "/", key: "nav.overview", icon: LayoutGrid },
  { to: "/tips", key: "nav.tips", icon: Lightbulb },
  { to: "/uncertainty", key: "nav.uncertainty", icon: Gauge },
  { to: "/validation", key: "nav.validation", icon: UserCheck },
  { to: "/transparency", key: "nav.transparency", icon: ScrollText },
  { to: "/upload", key: "nav.upload", icon: FileUp },
];

/** The arc mark, shared with the product site's logo and favicon. */
export function Mark({ className = "h-6 w-6" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={`shrink-0 ${className}`} aria-hidden>
      <path fill="#0f5257" d="M2.5 21.5V12a9.5 9.5 0 0 1 19 0v9.5h-6V12a3.5 3.5 0 0 0-7 0v9.5z" />
    </svg>
  );
}

function Select({ label, value, onChange, children }: { label: string; value: string; onChange: (v: string) => void; children: ReactNode }) {
  return (
    <label className="flex items-center gap-2 text-sm text-ink-500">
      <span>{label}</span>
      <span className="relative">
        <select value={value} onChange={(e) => onChange(e.target.value)} className="field appearance-none">
          {children}
        </select>
        <svg viewBox="0 0 12 12" className="pointer-events-none absolute right-2.5 top-1/2 h-3 w-3 -translate-y-1/2 text-ink-500" aria-hidden>
          <path d="M2.5 4.5 6 8l3.5-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    </label>
  );
}

export function ClassWeekPicker() {
  const { t, lang } = useI18n();
  const { classes, classCode, setClassCode, week, setWeek, weeks } = useAppState();
  if (!classes) return null;
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <Select label={t("common.class")} value={classCode ?? ""} onChange={setClassCode}>
        {classes.classes.map((c) => <option key={c.class_code} value={c.class_code}>{c.class_code}</option>)}
      </Select>
      <Select label={t("common.week")} value={week ?? ""} onChange={(v) => setWeek(v || null)}>
        <option value="">{t("common.allWeeks")}</option>
        {weeks.map((w) => <option key={w} value={w}>{weekLabel(w, lang)}</option>)}
      </Select>
    </div>
  );
}

function NavList({ onPick }: { onPick?: () => void }) {
  const { t } = useI18n();
  return (
    <nav aria-label={t("nav.main")} className="flex flex-col gap-1">
      {NAV.map(({ to, key, icon: Icon }) => (
        <NavLink key={to} to={to} end={to === "/"} onClick={onPick}
          className={({ isActive }) =>
            `group flex h-10 items-center gap-3 rounded-sm px-3 text-[15px] transition-[background-color,color,box-shadow] duration-150 ${
              isActive ? "bg-paper font-semibold text-ink-900 shadow-[0_1px_2px_rgba(20,30,45,.08),0_0_0_1px_rgba(20,20,20,.06)]"
                : "text-ink-700 hover:bg-ground-2"}`}>
          {({ isActive }) => (
            <>
              <Icon className={`h-[18px] w-[18px] shrink-0 ${isActive ? "text-accent" : "text-ink-500 group-hover:text-ink-700"}`} aria-hidden />
              {t(key)}
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}

function Brand() {
  const { t } = useI18n();
  return (
    <div className="flex items-center gap-2.5">
      <Mark className="h-7 w-7" />
      <div className="leading-tight">
        <div className="text-[17px] font-semibold tracking-[-0.01em] text-ink-900">{t("app.short")}</div>
        <div className="text-xs text-ink-500">{t("app.sub")}</div>
      </div>
    </div>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const { t, lang, setLang } = useI18n();
  const { health } = useAppState();
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <div className="min-h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-12 focus:z-[60] focus:rounded-sm focus:bg-paper focus:px-3 focus:py-2 focus:shadow-lg">
        {t("common.skip")}
      </a>
      <div role="note" className="sticky top-0 z-40 bg-ink-900 text-ground">
        <div className="mx-auto flex h-10 max-w-[1440px] items-center gap-2.5 px-4 text-sm sm:px-6 lg:px-8">
          <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden />
          <strong className="truncate font-semibold">{t("banner")}</strong>
          <span className="hidden text-[#9aa7b2] xl:inline">{t("banner.more", { k: health?.k_min_group ?? 5 })}</span>
        </div>
      </div>

      <div className="mx-auto flex max-w-[1440px] gap-10 px-4 sm:px-6 lg:px-8">
        <aside className="sticky top-10 hidden h-[calc(100vh-40px)] w-[232px] shrink-0 flex-col py-7 md:flex">
          <div className="mb-8 px-1"><Brand /></div>
          <NavList />
          <div className="mt-auto space-y-3 border-t border-[color:var(--rule)] px-1 pt-4 text-xs text-ink-500">
            {health && (
              <p className="flex items-start gap-1.5">
                {health.offline ? <WifiOff className="mt-px h-3.5 w-3.5 shrink-0" aria-hidden /> : <Wifi className="mt-px h-3.5 w-3.5 shrink-0" aria-hidden />}
                {health.offline ? t("status.offline") : t("status.online", { p: health.llm_provider })}
              </p>
            )}
            {health && <p className="break-all font-mono text-[11px] text-ink-500">{health.model_version}</p>}
            <a href="/" className="link-draw inline-flex items-center gap-1 text-ink-700">
              {t("nav.site")} <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
            </a>
          </div>
        </aside>

        <div className="min-w-0 flex-1 pb-20">
          <div className="flex min-h-[68px] flex-wrap items-center gap-3 border-b border-[color:var(--rule)] py-3">
            <button className="btn btn-secondary btn-sm -ml-1 w-10 px-0 md:hidden" onClick={() => setOpen(true)} aria-label={t("common.menu")} aria-expanded={open}>
              <Menu className="h-5 w-5" aria-hidden />
            </button>
            <div className="flex items-center gap-2 md:hidden"><Mark className="h-6 w-6" /><span className="font-semibold">{t("app.short")}</span></div>
            <div className="order-last w-full md:order-none md:w-auto"><ClassWeekPicker /></div>
            <button onClick={() => setLang(lang === "de" ? "en" : "de")} aria-label={t("lang.switchLabel")}
              className="btn btn-secondary btn-sm ml-auto">
              <Languages className="h-4 w-4" aria-hidden /> {t("lang.switch")}
            </button>
          </div>
          <main id="main" key={pathname} className="page-in pt-8" tabIndex={-1}>{children}</main>
        </div>
      </div>

      {open && (
        <div className="fixed inset-0 z-50 md:hidden" role="dialog" aria-modal="true" aria-label={t("nav.main")}>
          <div className="scrim-in absolute inset-0 bg-ink-900/35" onClick={() => setOpen(false)} />
          <div className="drawer-in absolute left-0 top-0 flex h-full w-[min(300px,86vw)] flex-col bg-ground p-5 shadow-2xl">
            <div className="mb-7 flex items-center justify-between">
              <Brand />
              <button onClick={() => setOpen(false)} className="btn btn-secondary btn-sm w-10 px-0" aria-label={t("common.close")}><X className="h-5 w-5" aria-hidden /></button>
            </div>
            <NavList onPick={() => setOpen(false)} />
            <a href="/" className="mt-auto inline-flex items-center gap-1 text-sm text-ink-700">
              {t("nav.site")} <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
            </a>
          </div>
        </div>
      )}
    </div>
  );
}
