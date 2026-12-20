import { api } from "../api";
import { useI18n } from "../i18n";
import { useAppState } from "../state";
import { ErrorBlock, Loading, PageHeader, SectionTitle, useLoad } from "../components/ui";
import { DecisionExplorer, Pipeline } from "../components/explain";

/** How one log becomes a domain or goes back to the teacher: the pipeline, then one real case. */
export default function Decides() {
  const { t } = useI18n();
  const { health } = useAppState();
  const m = useLoad(() => api.metrics(), []);
  const mm = m.data;
  return (
    <>
      <PageHeader title={t("dec.title")} lead={t("dec.lead2")} />
      {m.loading && <Loading h="h-64" />}
      {m.error && <ErrorBlock error={m.error} onRetry={m.retry} />}
      {mm && (
        <div className="section-rule">
          <section aria-labelledby="pipe">
            <SectionTitle id="pipe">{t("pipe.title")}</SectionTitle>
            <Pipeline tau={mm.thresholds.tau} delta={mm.thresholds.delta} llm={health?.llm_provider ?? null} />
          </section>
          <section aria-labelledby="ex">
            <SectionTitle id="ex">{t("ex.title")}</SectionTitle>
            <DecisionExplorer tau={mm.thresholds.tau} />
          </section>
        </div>
      )}
    </>
  );
}
