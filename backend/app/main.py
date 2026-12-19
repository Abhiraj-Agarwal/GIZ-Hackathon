"""FastAPI app: /api, the product site at / and the dashboard at /app/ (one process, one URL)."""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.routes import router
from app.core import pipeline
from app.core.paths import FRONTEND_DIST
from app.core.store import STORE

log = logging.getLogger("navigator")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    t0 = time.time()
    pipeline.get_engine()
    out = STORE.load_synthetic()
    log.warning("loaded %d synthetic logs (%d classified, %d abstained) in %.2fs", len(STORE),
                out.summary.n_classified, out.summary.n_abstained, time.time() - t0)
    yield


app = FastAPI(title="KI-Kompetenz-Navigator / AI Competence Navigator", version=__version__, lifespan=lifespan,
              description="Zero-PII, class-level AILit 2026 competence insights. No individual grading.")
app.include_router(router)

APP_DIST = FRONTEND_DIST / "app"
# Old dashboard URLs from before the product site moved in at / (bookmarks keep working).
LEGACY = {"tips", "uncertainty", "validation", "transparency", "upload"}

if (APP_DIST / "index.html").exists():
    # /       the static product site (frontend/site, copied into dist/ by the Vite build)
    # /app/*  the React dashboard, with an SPA fallback for its client-side routes
    app.mount("/app/assets", StaticFiles(directory=APP_DIST / "assets"), name="app-assets")
    if (FRONTEND_DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="site-assets")
    _ROOT = FRONTEND_DIST.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def front(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        f = (FRONTEND_DIST / path).resolve()
        if path and f.is_file() and _ROOT in f.parents:
            return FileResponse(f)
        if path == "app" or path.startswith("app/"):
            return FileResponse(APP_DIST / "index.html")
        if path.strip("/") in LEGACY:
            return RedirectResponse(f"/app/{path.strip('/')}", status_code=308)
        if not path and (FRONTEND_DIST / "index.html").exists():
            return FileResponse(FRONTEND_DIST / "index.html")
        if not path:
            return RedirectResponse("/app/", status_code=307)
        return JSONResponse({"detail": "Not Found"}, status_code=404)
else:
    @app.get("/", include_in_schema=False)
    def no_frontend():
        return JSONResponse({"detail": "frontend not built — run `make build`", "api": "/api/health", "docs": "/docs"})
