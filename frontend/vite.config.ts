import { cpSync, existsSync, readFileSync, rmSync, statSync } from "node:fs";
import { extname, join, normalize, resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

// One origin, two front ends:
//   /      the static product site (frontend/site, built with the taste-skill kit)
//   /app/  this React dashboard
const SITE = resolve(__dirname, "site");
const SKIP = [".taste-skill", "shots", ".gitignore"];
const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".mjs": "text/javascript",
  ".json": "application/json", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
  ".woff2": "font/woff2",
};

function productSite(): Plugin {
  return {
    name: "product-site",
    // dev: serve the site at / so `npm run dev` shows both, like the FastAPI server does
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const url = (req.url ?? "/").split("?")[0];
        if (url.startsWith("/app") || url.startsWith("/api") || url.startsWith("/@") || url.startsWith("/src") || url.startsWith("/node_modules")) return next();
        const rel = normalize(decodeURIComponent(url === "/" ? "/index.html" : url)).replace(/^([/\\])+/, "");
        const file = join(SITE, rel);
        if (!file.startsWith(SITE) || SKIP.some((s) => rel.startsWith(s)) || !existsSync(file) || !statSync(file).isFile()) return next();
        res.setHeader("content-type", MIME[extname(file)] ?? "application/octet-stream");
        res.end(readFileSync(file));
      });
    },
    // build: start from an empty dist/, then copy the site in next to dist/app/
    buildStart() {
      rmSync(resolve(__dirname, "dist"), { recursive: true, force: true });
    },
    closeBundle() {
      cpSync(SITE, resolve(__dirname, "dist"), {
        recursive: true,
        filter: (src) => !SKIP.some((s) => src.replace(/\\/g, "/").includes(`/site/${s}`)),
      });
    },
  };
}

export default defineConfig({
  base: "/app/",
  plugins: [react(), productSite()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8000" } },
  build: { outDir: "dist/app", emptyOutDir: true, chunkSizeWarningLimit: 900 },
});
