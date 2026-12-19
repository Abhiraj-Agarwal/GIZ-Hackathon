import { Download, FileText } from "lucide-react";
import { api } from "../api";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import { ErrorBlock, Loading, PageHeader, SectionTitle, useLoad } from "../components/ui";
import { TransparencyCard } from "../components/viz";
import { ExampleCard } from "../components/explain";

export default function Transparency() {
  const { t, lang } = useI18n();
  const { version } = useAppState();
  const label = useLoad(() => api.systemLabel(), [version]);
  const ex = useLoad(() => api.example("classified"), [version]);
  const download = () => {
    if (!label.data) return;
    const blob = new Blob([JSON.stringify(label.data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "transparency_label.json";
    a.click();
    URL.revokeObjectURL(a.href);
  };
  return (
    <>
      <PageHeader title={t("tr.title")} lead={t("tr.lead")}>
        <div className="flex gap-2">
          <button onClick={download} disabled={!label.data} className="inline-flex items-center gap-2 rounded-lg bg-ink-900 px-4 py-2 font-bold text-white hover:bg-ink-700 disabled:opacity-50">
            <Download className="h-4 w-4" aria-hidden /> {t("tr.json")}
          </button>
          <a href={api.systemLabelMarkdownUrl(lang)} download={`transparency_label_${lang}.md`}
            className="inline-flex items-center gap-2 rounded-lg border border-ink-300 bg-white px-4 py-2 font-bold text-ink-900 hover:bg-ink-50">
            <FileText className="h-4 w-4" aria-hidden /> {t("tr.md")}
          </a>
        </div>
      </PageHeader>
      <div className="grid gap-6 xl:grid-cols-[3fr_2fr]">
        <div>
          {label.loading && <Loading />}
          {label.error && <ErrorBlock error={label.error} onRetry={label.retry} />}
          {label.data && <TransparencyCard label={label.data} />}
        </div>
        <section className="panel h-fit p-5" aria-labelledby="exp">
          <SectionTitle id="exp" hint={t("tr.exampleHint")}>{t("tr.example")}</SectionTitle>
          {ex.loading && <Loading />}
          {ex.error && <ErrorBlock error={ex.error} onRetry={ex.retry} />}
          {ex.data && <ExampleCard ex={ex.data} />}
        </section>
      </div>
    </>
  );
}
