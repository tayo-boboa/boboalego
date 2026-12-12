"""Minimal coach PIN entry for the web shell.

The full coach dashboard and rate limiting arrive with T-029. This route exists
so the entry screen can keep the coach gear functional without exposing an
unfinished admin surface.
"""

from __future__ import annotations

import hmac
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from bioglow.api.deps import (
    COACH_COOKIE,
    get_assistance_runtime,
    get_settings,
    require_coach,
)
from bioglow.api.errors import ApiError
from bioglow.app_settings import (
    CONTENT_KEY,
    ENABLED_KEY,
    AppSettingsError,
    AppSettingsStore,
    CaptureState,
    read_capture_state,
)
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.config import Settings

router = APIRouter(prefix="/api/coach", tags=["coach"])

COACH_MAX_AGE = 2 * 60 * 60


class CoachLoginRequest(BaseModel):
    pin: str = Field(min_length=1, max_length=32)


@router.post("/login")
def login(
    payload: CoachLoginRequest,
    request: Request,
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, str]:
    if not hmac.compare_digest(payload.pin, settings.coach_pin):
        raise ApiError(401, "UNAUTHORIZED", "That PIN didn't work.")
    response.set_cookie(
        COACH_COOKIE,
        "coach",
        max_age=COACH_MAX_AGE,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        path="/",
    )
    return {"account": "coach"}


@router.post("/logout")
def logout(request: Request, response: Response) -> dict[str, str]:
    response.delete_cookie(
        COACH_COOKIE,
        path="/",
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )
    return {"status": "ok"}


class AssistanceTraceUpdate(BaseModel):
    enabled: bool | None = None
    content_mode: Literal["none", "redacted"] | None = None


def _state_body(
    state: CaptureState,
    settings: Settings,
    runtime: AssistanceRuntime,
) -> dict[str, object]:
    return {
        "enabled": state.enabled,
        "enabled_source": state.enabled_source,
        "content_mode": state.content_mode,
        "content_source": state.content_source,
        "env": {
            "enabled": settings.assistance_trace,
            "content_mode": _env_content_mode(settings),
        },
        "settings_ok": state.settings_ok,
        "capture": runtime.health(),
        "retention_days": settings.chat_retention_days,
    }


def _env_content_mode(settings: Settings) -> str:
    value = settings.assistance_trace_content.strip().lower()
    return value if value in {"none", "redacted"} else "none"


@router.get("/assistance-trace")
def get_assistance_trace(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    return _state_body(read_capture_state(settings), settings, runtime)


@router.put("/assistance-trace")
def put_assistance_trace(
    payload: AssistanceTraceUpdate,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    updates: dict[str, str] = {}
    if payload.enabled is not None:
        updates[ENABLED_KEY] = "on" if payload.enabled else "off"
    if payload.content_mode is not None:
        updates[CONTENT_KEY] = payload.content_mode
    if updates:
        store = AppSettingsStore(settings.db_path)
        try:
            store.write(updates)
        except AppSettingsError as error:
            raise ApiError(
                500,
                "SETTINGS_WRITE_FAILED",
                "The coach setting could not be saved.",
            ) from error
    state = read_capture_state(settings)
    runtime.configure(
        enabled=state.enabled, content_mode=state.content_mode
    )
    return _state_body(state, settings, runtime)


@router.delete("/assistance-trace")
def delete_assistance_trace(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    store = AppSettingsStore(settings.db_path)
    try:
        store.clear()
    except AppSettingsError as error:
        raise ApiError(
            500,
            "SETTINGS_WRITE_FAILED",
            "The coach override could not be cleared.",
        ) from error
    state = read_capture_state(settings)
    runtime.configure(
        enabled=state.enabled, content_mode=state.content_mode
    )
    return _state_body(state, settings, runtime)
