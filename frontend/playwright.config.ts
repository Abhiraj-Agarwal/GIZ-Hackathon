import { defineConfig } from "@playwright/test";

const py = process.env.PY ?? (process.platform === "win32" ? "..\\.venv\\Scripts\\python.exe" : "../.venv/bin/python");

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  use: { baseURL: "http://127.0.0.1:8010", channel: process.env.PW_CHANNEL ?? "chrome", viewport: { width: 1440, height: 900 } },
  webServer: {
    command: `${py} -m uvicorn app.main:app --host 127.0.0.1 --port 8010`,
    cwd: "../backend",
    url: "http://127.0.0.1:8010/api/health",
    reuseExistingServer: false,
    timeout: 120_000,
    env: { NAVIGATOR_DB: ":memory:", LLM_PROVIDER: "none" },
  },
});
