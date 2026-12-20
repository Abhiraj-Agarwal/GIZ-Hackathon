import type {
  Agreement, ClassList, ClassSummary, ClassifyResponse, Example, Framework, Health, Metrics, Tip,
  TransparencyLabel, ValidationItem,
} from "./types";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError(0, "network");
  }
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail ?? detail; } catch { /* not json */ }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  if (res.status === 204) return null as T;
  return res.json() as Promise<T>;
}

const q = (week?: string | null) => (week ? `?week=${encodeURIComponent(week)}` : "");
const json = (body: unknown): RequestInit => ({ method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

export const api = {
  health: () => req<Health>("/api/health"),
  framework: () => req<Framework>("/api/framework"),
  classes: () => req<ClassList>("/api/classes"),
  summary: (code: string, week?: string | null) => req<ClassSummary>(`/api/classes/${code}/summary${q(week)}`),
  tips: (code: string, week?: string | null) => req<{ tips: Tip[] }>(`/api/classes/${code}/tips${q(week)}`),
  tipFeedback: (code: string, tipId: string, useful: boolean) =>
    req<{ useful: number; not_useful: number }>(`/api/classes/${code}/tips/${tipId}/feedback`, json({ useful })),
  systemLabel: () => req<TransparencyLabel>("/api/transparency/system"),
  systemLabelMarkdownUrl: (lang: string) => `/api/transparency/system?format=md&lang=${lang}`,
  example: (kind: "classified" | "abstained" | "ambiguous" | "blind") => req<Example>(`/api/transparency/example?kind=${kind}`),
  /** Same, but resolves to null when the data holds no case of that kind (204) instead of failing. */
  exampleIfAny: (kind: "classified" | "abstained" | "ambiguous" | "blind") =>
    req<Example | null>(`/api/transparency/example?kind=${kind}&optional=true`),
  metrics: () => req<Metrics>("/api/metrics"),
  sample: (code: string, n = 10) => req<{ items: ValidationItem[] }>(`/api/validation/${code}/sample?n=${n}`, { method: "POST" }),
  label: (itemId: string, body: { label?: string; agree?: boolean }) =>
    req<{ stored: boolean; agrees_with_model: boolean }>(`/api/validation/items/${itemId}`, json(body)),
  agreement: (code: string) => req<Agreement>(`/api/validation/${code}/agreement`),
  upload: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return req<ClassifyResponse>("/api/classify", { method: "POST", body: fd });
  },
};
