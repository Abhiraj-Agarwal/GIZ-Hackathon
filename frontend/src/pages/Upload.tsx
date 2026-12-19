import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileUp, ShieldAlert } from "lucide-react";
import { api } from "../api";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import type { ClassifyResponse } from "../types";
import { ErrorBlock, Loading, PageHeader, SectionTitle } from "../components/ui";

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
  const stat = (n: number, label: string, tone = "text-ink-900") => (
    <div className="bg-white px-4 py-3">
      <div className={`num text-[2rem] font-bold leading-none ${tone}`}>{n}</div>
      <div className="mt-1 text-sm text-ink-500">{label}</div>
    </div>
  );
  return (
    <>
      <PageHeader title={t("up.title")} lead={t("up.lead")} />
      <div className="grid gap-6 lg:grid-cols-[3fr_2fr]">
        <div
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); send(e.dataTransfer.files[0]); }}
          className={`kariert flex min-h-[260px] flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed px-6 py-10 text-center ${drag ? "border-ink-900" : "border-ink-300"}`}>
          <FileUp className="h-8 w-8 text-ink-500" aria-hidden />
          <p className="text-lg font-bold text-ink-900">{t("up.drop")}</p>
          <p className="text-sm text-ink-500">{t("up.or")}</p>
          <button onClick={() => input.current?.click()} disabled={busy}
            className="rounded-lg bg-ink-900 px-4 py-2 font-bold text-white hover:bg-ink-700 disabled:opacity-50">{t("up.choose")}</button>
          <input ref={input} type="file" accept=".csv,.jsonl,.json,text/csv,application/json" className="sr-only" aria-label={t("up.choose")}
            onChange={(e) => send(e.target.files?.[0])} />
          <p className="max-w-sm text-xs text-ink-500">{t("up.demo")}</p>
        </div>
        <section className="panel p-5" aria-live="polite" aria-labelledby="res">
          <SectionTitle id="res">{t("up.result")}</SectionTitle>
          {busy && <Loading label={t("up.running")} />}
          {err && <ErrorBlock error={err} />}
          {!busy && !s && !err && <p className="text-sm text-ink-500">{t("up.privacy")}</p>}
          {s && (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-px overflow-hidden rounded-lg border border-ink-200 bg-ink-200">
                {stat(s.n_total, t("up.total"))}
                {stat(s.n_classified, t("up.classified"))}
                {stat(s.n_abstained, t("up.abstained"))}
              </div>
              <div className={`flex items-start gap-3 rounded-lg px-4 py-3 ${s.n_rejected_pii ? "border border-red-200 bg-red-50" : "bg-ink-50"}`}>
                <ShieldAlert className={`mt-0.5 h-5 w-5 shrink-0 ${s.n_rejected_pii ? "text-red-700" : "text-ink-500"}`} aria-hidden />
                <div>
                  <div className="font-bold text-ink-900"><span className="num">{s.n_rejected_pii}</span> {t("up.pii")}</div>
                  <p className="text-sm text-ink-700">{t("up.privacy")}</p>
                </div>
              </div>
              {s.n_invalid > 0 && (
                <div className="text-sm">
                  <div className="font-bold"><span className="num">{s.n_invalid}</span> {t("up.invalid")}</div>
                  <ul className="mt-1 list-disc pl-5 text-ink-700">
                    {s.invalid_rows.slice(0, 5).map((r) => <li key={r.row}>{t("up.invalidHint", { r: r.row + 1, e: r.errors.map((x) => `${x.loc} (${x.type})`).join(", ") })}</li>)}
                  </ul>
                </div>
              )}
              <button onClick={() => { if (target) { setClassCode(target.code); setTimeout(() => setWeek(target.week), 0); } nav("/"); }}
                className="rounded-lg bg-ink-900 px-4 py-2 font-bold text-white hover:bg-ink-700">{t("up.go")}</button>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
