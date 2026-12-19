import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api } from "./api";
import type { ClassList, Competence, DomainInfo, Domain, Health } from "./types";

type Ctx = {
  classes: ClassList | null; classCode: string | null; setClassCode: (c: string) => void;
  week: string | null; setWeek: (w: string | null) => void;
  weeks: string[]; setWeeks: (w: string[]) => void;
  health: Health | null; competences: Competence[]; domains: DomainInfo[];
  refresh: () => void; version: number; loadError: string | null;
};
const AppState = createContext<Ctx | null>(null);

function stored(key: string): string | null {
  try { return localStorage.getItem(key); } catch { return null; }
}

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [classes, setClasses] = useState<ClassList | null>(null);
  const [classCode, setClassCodeState] = useState<string | null>(stored("class"));
  const [week, setWeek] = useState<string | null>(null);
  const [weeks, setWeeks] = useState<string[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [competences, setCompetences] = useState<Competence[]>([]);
  const [domains, setDomains] = useState<DomainInfo[]>([]);
  const [version, setVersion] = useState(0);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    Promise.all([api.classes(), api.health(), api.framework()])
      .then(([c, h, f]) => {
        if (!alive) return;
        setClasses(c); setHealth(h); setCompetences(f.competences); setDomains(f.domains); setLoadError(null);
        const codes = c.classes.map((x) => x.class_code);
        setClassCodeState((cur) => (cur && codes.includes(cur) ? cur : codes.includes("8A-2027") ? "8A-2027" : codes[0] ?? null));
      })
      .catch((e: Error) => alive && setLoadError(e.message));
    return () => { alive = false; };
  }, [version]);

  const value = useMemo<Ctx>(() => ({
    classes, classCode, week, weeks, setWeeks, health, competences, domains, version, loadError,
    setClassCode: (c) => { setClassCodeState(c); setWeek(null); try { localStorage.setItem("class", c); } catch { /* ignore */ } },
    setWeek,
    refresh: () => setVersion((v) => v + 1),
  }), [classes, classCode, week, weeks, health, competences, domains, version, loadError]);
  return <AppState.Provider value={value}>{children}</AppState.Provider>;
}

export function useAppState(): Ctx {
  const c = useContext(AppState);
  if (!c) throw new Error("useAppState outside provider");
  return c;
}

export const DOMAIN_COLOR: Record<Domain, string> = { ENG: "#257de0", CRE: "#f47230", MAN: "#00b894", SHA: "#f2a600" };
/** Same hues, a light tint for backgrounds behind text (text always stays in ink). */
export const DOMAIN_TINT: Record<Domain, string> = { ENG: "#e3effc", CRE: "#fdeadf", MAN: "#d9f5ee", SHA: "#fdf1d6" };

export function useDomainName() {
  const { domains } = useAppState();
  return (code: Domain, lang: "de" | "en") => {
    const d = domains.find((x) => x.code === code);
    return d ? (lang === "de" ? d.name_de : d.name_en) : code;
  };
}
