import { useEffect, type ReactNode } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { Globe } from "lucide-react";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import { PageBoundary } from "./ui";
import { weekLabel } from "./viz";

/** Four jobs, four tabs, in demo order. Everything else lives inside a page, behind "More". */
const NAV = [
  { to: "/", key: "nav.class" },
  { to: "/decides", key: "nav.decides" },
  { to: "/check", key: "nav.check" },
  { to: "/upload", key: "nav.uploadShort" },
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

function Tabs() {
  const { t } = useI18n();
  return (
    <nav aria-label={t("nav.main")} className="order-4 flex w-full gap-1 lg:order-2 lg:w-auto">
      {NAV.map(({ to, key }) => (
        <NavLink key={to} to={to} end={to === "/"}
          className={({ isActive }) =>
            `flex min-h-[44px] flex-auto items-center justify-center whitespace-nowrap rounded-sm px-1.5 text-[15px] transition-colors duration-150 sm:px-3.5 sm:text-[16px] xl:px-3 lg:min-h-[40px] lg:flex-none ${
              isActive ? "bg-paper font-semibold text-ink-900" : "text-ink-500 hover:text-ink-900"}`}>
          {t(key)}
        </NavLink>
      ))}
    </nav>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const { t, lang, setLang } = useI18n();
  const { pathname } = useLocation();
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);

  return (
    <div className="min-h-screen pb-16">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[60] focus:rounded-sm focus:bg-paper focus:px-3 focus:py-2 focus:shadow-lg">
        {t("common.skip")}
      </a>
      <header className="mx-auto flex max-w-[1088px] flex-wrap items-center gap-x-5 gap-y-3 px-4 py-4 sm:px-6">
        <a href="/" className="order-1 flex min-h-[44px] items-center gap-2.5 text-[18px] font-semibold tracking-[-0.01em] text-ink-900">
          <Mark className="h-6 w-6" />{t("app.short")}<span className="sr-only"> ({t("nav.site")})</span>
        </a>
        <Tabs />
        {/* Upload does not depend on class or week, so the picker steps aside there (it keeps its space on desktop). */}
        <div className={`order-3 w-full lg:order-4 xl:order-3 xl:ml-auto xl:w-auto ${pathname === "/upload" ? "hidden xl:invisible xl:block" : ""}`}><ClassWeekPicker /></div>
        <button type="button" onClick={() => setLang(lang === "de" ? "en" : "de")} aria-label={t("lang.switchLabel")}
          lang={lang === "de" ? "en" : "de"} className="btn btn-secondary btn-sm order-2 ml-auto gap-1.5 lg:order-3 xl:order-4 xl:ml-0">
          <Globe className="h-4 w-4" aria-hidden />{t("lang.switch")}
        </button>
      </header>
      <main id="main" key={pathname} tabIndex={-1}
        className="sheet page-in mx-2 max-w-[1040px] px-5 pb-12 pt-8 sm:mx-6 sm:px-10 sm:pt-10 min-[1100px]:mx-auto lg:px-16 lg:pb-14 lg:pt-12">
        <PageBoundary title={t("err.title")} action={t("err.reload")}>{children}</PageBoundary>
      </main>
    </div>
  );
}
