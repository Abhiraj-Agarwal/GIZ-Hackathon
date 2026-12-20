import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import type { ClassifyResponse } from "../types";
import { ErrorBlock, Loading, PageHeader } from "../components/ui";

const DEMO = "/app/demo_upload.csv";
const TEMPLATE = "/app/template.csv";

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
      // jump target: the class/week named in the file itself, never from rejected rows
      const text = await f.text();
      const m = text.match(/([A-Z0-9]{2,6}-\d{4}).*?(\d{4}-W\d{2})/);
      if (m) setTarget({ code: m[1], week: m[2] });
    } catch (e) { setErr(e as Error); }
    setBusy(false);
  };
  const demo = async () => {
    setErr(null);
    try {
      const r = await fetch(DEMO);
      if (!r.ok) throw new Error(`${r.status}`);
      await send(new File([await r.blob()], "demo_upload.csv", { type: "text/csv" }));
    } catch (e) { setErr(e as Error); }
  };

  const s = res?.summary;
  const line = "flex items-baseline justify-between gap-6 border-t border-[color:var(--rule)] py-2.5";
  return (
    <>
      <PageHeader title={t("up.title2")} lead={t("up.lead2")} />
      <div className="max-w-[640px]">
        <div
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); send(e.dataTransfer.files[0]); }}
          className={`flex flex-col items-center gap-4 rounded-md border-[1.5px] border-dashed px-6 py-12 text-center transition-colors duration-200 ${drag ? "border-accent bg-accent-50" : "border-ink-300"}`}>
          <p className="text-[18px] text-ink-900">{t("up.drop")}</p>
          <div className="flex flex-wrap justify-center gap-2">
            <button onClick={() => input.current?.click()} disabled={busy} className="btn btn-primary">{t("up.choose")}</button>
            <button onClick={demo} disabled={busy} className="btn btn-secondary">{t("up.demoBtn")}</button>
          </div>
          <input ref={input} type="file" accept=".csv,.jsonl,.json,text/csv,application/json" className="sr-only" aria-label={t("up.choose")}
            onChange={(e) => send(e.target.files?.[0])} />
        </div>
        <p className="mt-3 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 text-[14px] text-ink-500">
          <span>{t("up.note")}</span>
          <a href={TEMPLATE} download="navigator_template.csv" className="font-semibold text-accent underline decoration-accent/30 underline-offset-[3px] hover:decoration-accent">{t("up.template")}</a>
        </p>

        <div className="mt-10" aria-live="polite">
          {busy && <Loading label={t("up.running")} h="h-12" />}
          {err && <ErrorBlock error={err} />}
          {s && (
            <div>
              <h2 className="mb-3 text-[20px] font-semibold text-ink-900">{t("up.result")}</h2>
              {/* The batch as the pipeline saw it: read → checked for personal data → sorted or left to you. */}
              <ol className="space-y-6">
                <li>
                  <h3 className="mb-1 font-mono text-xs uppercase tracking-[0.06em] text-ink-500">01 · {t("up.step1")}</h3>
                  <dl className="text-[16px]">
                    <div className={line}><dt className="text-ink-500">{t("up.total")}</dt><dd className="num text-ink-900">{s.n_total}</dd></div>
                  </dl>
                </li>
                <li>
                  <h3 className="mb-1 font-mono text-xs uppercase tracking-[0.06em] text-ink-500">02 · {t("up.step2")}</h3>
                  <dl className="text-[16px]">
                    <div className={line}><dt className="text-ink-500">{t("up.pii")}</dt><dd className="num font-semibold text-ink-900">{s.n_rejected_pii}</dd></div>
                    {s.n_invalid > 0 && <div className={line}><dt className="text-ink-500">{t("up.invalid")}</dt><dd className="num text-ink-900">{s.n_invalid}</dd></div>}
                  </dl>
                </li>
                <li>
                  <h3 className="mb-1 font-mono text-xs uppercase tracking-[0.06em] text-ink-500">03 · {t("up.step3")}</h3>
                  <dl className="text-[16px]">
                    <div className={line}><dt className="text-ink-500">{t("up.classified")}</dt><dd className="num text-ink-900">{s.n_classified}</dd></div>
                    <div className={line}><dt className="text-ink-500">{t("up.abstained2")}</dt><dd className="num text-ink-900">{s.n_abstained}</dd></div>
                  </dl>
                </li>
              </ol>
              <p className="mt-3 text-[14px] text-ink-500">{t("up.privacy")}</p>
              {s.n_invalid > 0 && (
                <ul className="mt-3 list-disc space-y-0.5 pl-5 text-sm text-ink-700 marker:text-ink-300">
                  {s.invalid_rows.slice(0, 5).map((r) => <li key={r.row}>{t("up.invalidHint", { r: r.row + 1, e: r.errors.map((x) => `${x.loc} (${x.type})`).join(", ") })}</li>)}
                </ul>
              )}
              <button onClick={() => { if (target) { setClassCode(target.code); setTimeout(() => setWeek(target.week), 0); } nav("/"); }}
                className="btn btn-primary mt-6">{t("up.go2")}</button>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
