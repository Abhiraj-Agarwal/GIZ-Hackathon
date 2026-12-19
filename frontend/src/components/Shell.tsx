import { useState, type ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { BookOpenCheck, FileUp, Gauge, Languages, LayoutGrid, Lightbulb, Menu, ScrollText, ShieldCheck, UserCheck, WifiOff, X } from "lucide-react";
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

function Mark() {
  return (
    <svg viewBox="0 0 32 32" className="h-8 w-8 shrink-0" aria-hidden>
      <rect width="32" height="32" rx="7" fill="#18212f" />
      <rect x="6" y="8" width="4" height="16" rx="1.5" fill="#257de0" />
      <rect x="12" y="12" width="4" height="12" rx="1.5" fill="#f47230" />
      <rect x="18" y="10" width="4" height="14" rx="1.5" fill="#00b894" />
      <rect x="24" y="15" width="4" height="9" rx="1.5" fill="#f2a600" />
    </svg>
  );
}

export function ClassWeekPicker() {
  const { t, lang } = useI18n();
  const { classes, classCode, setClassCode, week, setWeek, weeks } = useAppState();
  if (!classes) return null;
  return (
    <div className="flex flex-wrap items-center gap-3">
      <label className="flex items-center gap-2 text-sm text-ink-500">
        {t("common.class")}
        <select value={classCode ?? ""} onChange={(e) => setClassCode(e.target.value)}
          className="rounded-md border border-ink-200 bg-white px-2.5 py-1.5 text-[15px] font-bold text-ink-900">
          {classes.classes.map((c) => <option key={c.class_code} value={c.class_code}>{c.class_code}</option>)}
        </select>
      </label>
      <label className="flex items-center gap-2 text-sm text-ink-500">
        {t("common.week")}
        <select value={week ?? ""} onChange={(e) => setWeek(e.target.value || null)}
          className="rounded-md border border-ink-200 bg-white px-2.5 py-1.5 text-[15px] text-ink-900">
          <option value="">{t("common.allWeeks")}</option>
          {weeks.map((w) => <option key={w} value={w}>{weekLabel(w, lang)}</option>)}
        </select>
      </label>
    </div>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const { t, lang, setLang } = useI18n();
  const { health } = useAppState();
  const [open, setOpen] = useState(false);

  const nav = (
    <nav aria-label={t("nav.main")} className="flex flex-col gap-0.5">
      {NAV.map(({ to, key, icon: Icon }) => (
        <NavLink key={to} to={to} end={to === "/"} onClick={() => setOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-2 text-[15px] transition-colors ${
              isActive ? "bg-ink-900 font-bold text-white" : "text-ink-700 hover:bg-ink-100"}`}>
          <Icon className="h-[18px] w-[18px] shrink-0" aria-hidden />
          {t(key)}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2">
        Skip to content
      </a>
      <div role="note" className="sticky top-0 z-40 border-b border-ink-900 bg-ink-900 text-white">
        <div className="mx-auto flex max-w-[1320px] items-center gap-2.5 px-4 py-2 text-sm sm:px-6">
          <ShieldCheck className="h-4 w-4 shrink-0 text-[#7fd3bd]" aria-hidden />
          <strong className="font-bold">{t("banner")}</strong>
          <span className="hidden text-ink-300 lg:inline">{t("banner.more", { k: health?.k_min_group ?? 5 })}</span>
        </div>
      </div>

      <div className="mx-auto flex max-w-[1320px] gap-8 px-4 sm:px-6">
        <aside className="sticky top-[41px] hidden h-[calc(100vh-41px)] w-60 shrink-0 flex-col py-6 md:flex">
          <div className="mb-7 flex items-center gap-3 px-1">
            <Mark />
            <div className="leading-tight">
              <div className="font-bold text-ink-900">{t("app.name")}</div>
              <div className="text-xs text-ink-500">{t("app.sub")}</div>
            </div>
          </div>
          {nav}
          <div className="mt-auto space-y-3 px-1 text-xs text-ink-500">
            {health && (
              <p className="flex items-start gap-1.5">
                {health.offline ? <WifiOff className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden /> : <BookOpenCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />}
                {health.offline ? t("status.offline") : t("status.online", { p: health.llm_provider })}
              </p>
            )}
            {health && <p className="num break-all text-ink-500">{health.model_version}</p>}
          </div>
        </aside>

        <div className="min-w-0 flex-1 pb-16">
          <div className="flex items-center justify-between gap-3 border-b border-ink-200 py-3">
            <button className="rounded-md p-1.5 md:hidden" onClick={() => setOpen(true)} aria-label="Menu" aria-expanded={open}>
              <Menu className="h-5 w-5" aria-hidden />
            </button>
            <ClassWeekPicker />
            <button onClick={() => setLang(lang === "de" ? "en" : "de")} aria-label={t("lang.switchLabel")}
              className="ml-auto inline-flex items-center gap-1.5 rounded-md border border-ink-200 bg-white px-2.5 py-1.5 text-sm font-bold text-ink-700 hover:bg-ink-50">
              <Languages className="h-4 w-4" aria-hidden /> {t("lang.switch")}
            </button>
          </div>
          <main id="main" className="pt-6" tabIndex={-1}>{children}</main>
        </div>
      </div>

      {open && (
        <div className="fixed inset-0 z-50 md:hidden" role="dialog" aria-modal="true">
          <div className="absolute inset-0 bg-ink-900/40" onClick={() => setOpen(false)} />
          <div className="absolute left-0 top-0 h-full w-72 bg-white p-5 shadow-xl">
            <div className="mb-6 flex items-center justify-between">
              <div className="flex items-center gap-2"><Mark /><span className="font-bold">{t("app.name")}</span></div>
              <button onClick={() => setOpen(false)} aria-label={t("common.close")}><X className="h-5 w-5" /></button>
            </div>
            {nav}
          </div>
        </div>
      )}
    </div>
  );
}
