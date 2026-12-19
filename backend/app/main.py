"""FastAPI app: /api + the built frontend at / (one process, one URL)."""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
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

if (FRONTEND_DIST / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        f = FRONTEND_DIST / path
        if path and f.is_file() and FRONTEND_DIST in f.resolve().parents:
            return FileResponse(f)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def no_frontend():
        return JSONResponse({"detail": "frontend not built — run `make build`", "api": "/api/health", "docs": "/docs"})
