"""FastAPI application for the BIOGLOW companion.

The API owns the only server process. In development Vite proxies ``/api`` here;
in production FastAPI also serves the static Vite build from ``web/dist``.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from bioglow.api.auth import KidStore
from bioglow.api.errors import install_error_handlers
from bioglow.api.routes_admin import router as admin_router
from bioglow.api.routes_assistance import router as assistance_router
from bioglow.api.routes_coach import router as coach_router
from bioglow.api.routes_game_lab import router as game_lab_router
from bioglow.api.routes_kid import router as kid_router
from bioglow.api.routes_packs import router as packs_router
from bioglow.api.routes_projects import router as projects_router
from bioglow.api.routes_sessions import router as sessions_router
from bioglow.api.routes_voice import router as voice_router
from bioglow.api.security import install_security_headers
from bioglow.app_settings import read_capture_state
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.coach_auth import CoachAuth
from bioglow.config import Settings
from bioglow.ops_pulse import PULSE_INTERVAL_SECONDS, compute_pulse
from bioglow.packs import pack_status

SERVICE_NAME = "bioglow-companion"
SERVICE_VERSION = "0.1.0"
WEB_DIST = Path(__file__).resolve().parents[3] / "web" / "dist"
FUN_MEDIA = (
    Path(__file__).resolve().parents[3]
    / "web"
    / "public"
    / "media"
    / "fun"
)


def _web_state(dist: Path) -> str:
    return "built" if (dist / "index.html").is_file() else "not built"


logger = logging.getLogger(__name__)

SECONDS_PER_DAY = 24 * 60 * 60


async def _daily_sweep(
    runtime: AssistanceRuntime, retention_days: int
) -> None:
    while True:
        await asyncio.sleep(SECONDS_PER_DAY)
        if runtime.active:
            runtime.sweep(retention_days)


async def _pulse_loop(settings: Settings, runtime: AssistanceRuntime) -> None:
    while True:
        await asyncio.sleep(PULSE_INTERVAL_SECONDS)
        try:
            await asyncio.to_thread(
                compute_pulse, settings, runtime, record=True
            )
        except Exception:  # noqa: BLE001 - housekeeping never breaks serving
            logger.warning("operational pulse failed")


def create_app(
    *,
    web_dist: Path | None = None,
    kid_store: KidStore | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    """Create the API, optionally pointing static serving at another build."""
    dist = WEB_DIST if web_dist is None else web_dist
    settings = settings or Settings.from_env()
    runtime = AssistanceRuntime.from_settings(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        state = read_capture_state(settings)
        runtime.configure(
            enabled=state.enabled, content_mode=state.content_mode
        )
        runtime.sweep(settings.chat_retention_days)
        sweeper = asyncio.create_task(
            _daily_sweep(runtime, settings.chat_retention_days)
        )
        pulse = asyncio.create_task(_pulse_loop(settings, runtime))
        try:
            yield
        finally:
            sweeper.cancel()
            pulse.cancel()
            runtime.stop()

    app = FastAPI(
        title="BIOGLOW Companion",
        description="Local-first club companion for the BIOGLOW season.",
        version=SERVICE_VERSION,
        lifespan=lifespan,
    )
    install_security_headers(app)
    app.state.settings = settings
    app.state.assistance_runtime = runtime
    app.state.coach_auth = CoachAuth(
        settings.db_path, settings.data_dir / "coach-auth.key"
    )
    app.state.kid_store = kid_store
    install_error_handlers(app)
    app.include_router(kid_router)
    app.include_router(coach_router)
    app.include_router(admin_router)
    app.include_router(sessions_router)
    app.include_router(assistance_router)
    app.include_router(voice_router)
    app.include_router(game_lab_router)
    app.include_router(packs_router)
    app.include_router(projects_router)
    if app.state.settings.media_dir.is_dir():
        app.mount(
            "/media",
            StaticFiles(directory=app.state.settings.media_dir),
            name="media",
        )
    fun_dir = FUN_MEDIA if FUN_MEDIA.is_dir() else dist / "media" / "fun"
    if fun_dir.is_dir():
        app.mount("/fun", StaticFiles(directory=fun_dir), name="fun")

    @app.get("/api/health", tags=["system"])
    @app.get("/health", include_in_schema=False)
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "service": SERVICE_NAME,
            "version": SERVICE_VERSION,
            "web": _web_state(dist),
            "offline": app.state.settings.offline,
            "packs": pack_status(),
            "capture": app.state.assistance_runtime.health(),
        }

    if not (dist / "index.html").is_file():

        @app.get("/", include_in_schema=False)
        def web_not_built() -> dict[str, Any]:
            return {
                "service": SERVICE_NAME,
                "status": "ok",
                "web": "not built",
                "next": "Run npm run build in web/",
            }

        return app

    assets = dist / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False, response_model=None)
    def web_app(full_path: str) -> Response:
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)

        root = dist.resolve()
        candidate = (dist / full_path).resolve()
        if candidate.is_file() and root in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(dist / "index.html")

    return app


app = create_app()
