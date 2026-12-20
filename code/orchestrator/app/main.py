"""XFAiImageAgent orchestrator entry (M6)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.migrate import migrate
from app.logging_setup import setup_logging
from app.queue.worker import start_worker, stop_worker
from app.routes import assets, chat, exports, jobs, models, priv, projects, sessions, settings

APP_VERSION = "0.6.0"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    migrate()
    await start_worker()
    yield
    await stop_worker()


app = FastAPI(
    title="XFAiImageAgent Orchestrator",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:3101",
        "http://localhost:3101",
        "tauri://localhost",
        "http://tauri.localhost",
        "https://tauri.localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(settings.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(sessions.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(assets.router, prefix="/api/v1")
app.include_router(exports.router, prefix="/api/v1")
app.include_router(priv.router, prefix="/api/v1")
app.include_router(models.router, prefix="/api/v1")


@app.get("/api/v1/health")
async def health() -> dict:
    """Extended health (CAP-PRIV-02). Keep legacy fields for older clients."""
    from app import settings_store
    from app.fs.paths import get_data_root
    from app.priv.health import run_health
    from app.queue import job_store

    s = settings_store.get_all()
    report = await run_health()
    return {
        **report,
        "version": APP_VERSION,
        "comfy_configured": bool(s.get("comfy_base_url")),
        "comfy_last_test_ok": s.get("comfy_last_test_ok"),
        "jobs_running": job_store.count_running(),
        "data_root": str(get_data_root()),
    }


def run() -> None:
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8101, reload=False)


if __name__ == "__main__":
    run()
