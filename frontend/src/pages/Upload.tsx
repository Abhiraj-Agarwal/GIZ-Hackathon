import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileUp, ShieldAlert, ShieldCheck } from "lucide-react";
import { api } from "../api";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import type { ClassifyResponse } from "../types";
import { ErrorBlock, Loading, PageHeader, SectionTitle, Stat } from "../components/ui";

export default function Upload() {
  const { t } = useI18n();
  const nav = useNavigate();
  const { refresh, setClassCode, setWeek } = useAppState();
  const input = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<Error | null>(null);
  const [res, setRes] = useState<ClassifyResponse | null>(null);
  const [target, setTarget] = useState<{ code: string; week: string } | null>(null);

  const send = async (f: File | undefined) => {
    if (!f) return;
    setBusy(true); setErr(null); setRes(null);
    try {
      const r = await api.upload(f);
      setRes(r);
      refresh();
      // jump target: the class/week that received the most stored logs — read from the file itself, never from rejected rows
      const text = await f.text();
      const m = text.match(/([A-Z0-9]{2,6}-\d{4}).*?(\d{4}-W\d{2})/);
      if (m) setTarget({ code: m[1], week: m[2] });
    } catch (e) { setErr(e as Error); }
    setBusy(false);
  };

  const s = res?.summary;
  return (
    <>
      <PageHeader title={t("up.title")} lead={t("up.lead")} />
      <div className="grid items-start gap-6 lg:grid-cols-[3fr_2fr]">
        <div
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); send(e.dataTransfer.files[0]); }}
          className={`flex min-h-[320px] flex-col items-center justify-center gap-3 rounded-lg border-[1.5px] border-dashed px-6 py-12 text-center transition-[background-color,border-color] duration-200 ${drag ? "border-accent bg-accent-50" : "border-ink-300 bg-paper/70"}`}>
          <span className="grid h-14 w-14 place-items-center rounded-md bg-white shadow-[var(--shadow)]">
            <FileUp className="h-6 w-6 text-accent" aria-hidden />
          </span>
          <p className="mt-2 text-[21px] font-semibold tracking-[-0.015em] text-ink-900">{t("up.drop")}</p>
          <p className="text-sm text-ink-500">{t("up.or")}</p>
          <button onClick={() => input.current?.click()} disabled={busy} className="btn btn-primary">{t("up.choose")}</button>
          <input ref={input} type="file" accept=".csv,.jsonl,.json,text/csv,application/json" className="sr-only" aria-label={t("up.choose")}
            onChange={(e) => send(e.target.files?.[0])} />
          <p className="mt-2 max-w-sm text-xs leading-relaxed text-ink-500">{t("up.demo")}</p>
        </div>
        <section className="panel p-6" aria-live="polite" aria-labelledby="res">
          <SectionTitle id="res">{t("up.result")}</SectionTitle>
          {busy && <Loading label={t("up.running")} />}
          {err && <ErrorBlock error={err} />}
          {!busy && !s && !err && (
            <p className="flex items-start gap-2 text-sm leading-relaxed text-ink-700">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />{t("up.privacy")}
            </p>
          )}
          {s && (
            <div className="space-y-5">
              <div className="grid grid-cols-3 gap-px overflow-hidden rounded-sm border border-[color:var(--rule)] bg-[color:var(--rule)]">
                <Stat label={t("up.total")} className="bg-white">{s.n_total}</Stat>
                <Stat label={t("up.classified")} className="bg-white">{s.n_classified}</Stat>
                <Stat label={t("up.abstained")} className="bg-white">{s.n_abstained}</Stat>
              </div>
              <div className={`flex items-start gap-3 rounded-sm px-4 py-3.5 ${s.n_rejected_pii ? "border border-[#e7b9b4] bg-[#fbefed]" : "bg-ground-2/60"}`}>
                <ShieldAlert className={`mt-0.5 h-5 w-5 shrink-0 ${s.n_rejected_pii ? "text-bad" : "text-ink-500"}`} aria-hidden />
                <div>
                  <div className="font-semibold text-ink-900"><span className="num">{s.n_rejected_pii}</span> {t("up.pii")}</div>
                  <p className="mt-0.5 text-sm leading-relaxed text-ink-700">{t("up.privacy")}</p>
                </div>
              </div>
              {s.n_invalid > 0 && (
                <div className="text-sm">
                  <div className="font-semibold"><span className="num">{s.n_invalid}</span> {t("up.invalid")}</div>
                  <ul className="mt-1.5 list-disc space-y-0.5 pl-5 text-ink-700 marker:text-ink-300">
                    {s.invalid_rows.slice(0, 5).map((r) => <li key={r.row}>{t("up.invalidHint", { r: r.row + 1, e: r.errors.map((x) => `${x.loc} (${x.type})`).join(", ") })}</li>)}
                  </ul>
                </div>
              )}
              <button onClick={() => { if (target) { setClassCode(target.code); setTimeout(() => setWeek(target.week), 0); } nav("/"); }}
                className="btn btn-primary w-full sm:w-auto">{t("up.go")}</button>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
