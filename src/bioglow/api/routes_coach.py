"""Minimal coach PIN entry for the web shell.

The full coach dashboard and rate limiting arrive with T-029. This route exists
so the entry screen can keep the coach gear functional without exposing an
unfinished admin surface.
"""

from __future__ import annotations

import socket
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, Field

from bioglow.api.auth import KidStore
from bioglow.api.deps import (
    COACH_COOKIE,
    get_assistance_runtime,
    get_coach_auth,
    get_kid_store,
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
from bioglow.assistance_export import (
    ExportError,
    build_dataset,
)
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.coach_auth import (
    CoachAuth,
    CoachAuthError,
    credential_state,
    hash_new_pin,
    validate_coach_pin,
    validate_team_code,
    verify_coach_pin,
)
from bioglow.coach_traces import (
    REASONS,
    REVIEW_STATES,
    STATUSES,
    THUMB_FILTERS,
    TraceCursorError,
    TraceFilters,
    TraceStoreBusy,
    delete_run,
    delete_traces,
    get_trace,
    list_traces,
    save_review,
)
from bioglow.config import Settings

router = APIRouter(prefix="/api/coach", tags=["coach"])

COACH_MAX_AGE = 15 * 60


class CoachLoginRequest(BaseModel):
    pin: str = Field(min_length=1, max_length=32)


def _issue_token_cookie(
    response: Response, request: Request, auth: CoachAuth
) -> None:
    try:
        token = auth.issue_token()
    except CoachAuthError as error:
        raise ApiError(
            503,
            "COACH_AUTH_UNAVAILABLE",
            "Coach sign-in is unavailable. Check the data folder.",
        ) from error
    response.set_cookie(
        COACH_COOKIE,
        token,
        max_age=COACH_MAX_AGE,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        path="/",
    )


@router.post("/login")
def login(
    payload: CoachLoginRequest,
    request: Request,
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
    auth: Annotated[CoachAuth, Depends(get_coach_auth)],
) -> dict[str, object]:
    locked = auth.locked_for()
    if locked:
        raise ApiError(
            429,
            "COACH_LOCKED",
            f"Too many attempts. Try again in {locked} seconds.",
        )
    if not verify_coach_pin(settings, auth, payload.pin):
        auth.record_failure()
        raise ApiError(401, "UNAUTHORIZED", "That PIN didn't work.")
    auth.reset_failures()
    _issue_token_cookie(response, request, auth)
    return {"account": "coach", "expires_in": COACH_MAX_AGE}


def _lan_addresses() -> list[str]:
    """Private IPv4 addresses this laptop can be reached on (LAN mode)."""
    found: set[str] = set()
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("8.8.8.8", 80))
            found.add(str(probe.getsockname()[0]))
        finally:
            probe.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(
            socket.gethostname(), None, socket.AF_INET
        ):
            found.add(str(info[4][0]))
    except OSError:
        pass

    def private(address: str) -> bool:
        if address.startswith(("10.", "192.168.")):
            return True
        if address.startswith("172."):
            try:
                second = int(address.split(".")[1])
            except (IndexError, ValueError):
                return False
            return 16 <= second <= 31
        return False

    return sorted(address for address in found if private(address))


@router.get("/network")
def coach_network(
    request: Request,
    _coach: Annotated[None, Depends(require_coach)],
) -> dict[str, object]:
    scheme = (
        request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
        or request.url.scheme
    )
    host = request.headers.get("host") or request.url.netloc
    port = request.url.port or 8000
    return {
        "origin": f"{scheme}://{host}",
        "host": host,
        "scheme": scheme,
        "port": port,
        "lan_urls": [
            f"http://{address}:{port}" for address in _lan_addresses()
        ],
    }


@router.get("/session")
def coach_session(
    _coach: Annotated[None, Depends(require_coach)],
) -> dict[str, str]:
    """Cheap session probe so the UI can keep coach navigation open."""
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


class CredentialsUpdate(BaseModel):
    current_pin: str = Field(min_length=1, max_length=64)
    team_code: str | None = Field(default=None, max_length=64)
    coach_pin: str | None = Field(default=None, max_length=64)


@router.get("/credentials")
def get_credentials(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    auth: Annotated[CoachAuth, Depends(get_coach_auth)],
) -> dict[str, object]:
    return credential_state(settings, auth)


@router.put("/credentials")
def put_credentials(
    payload: CredentialsUpdate,
    request: Request,
    response: Response,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    auth: Annotated[CoachAuth, Depends(get_coach_auth)],
    kid_store: Annotated[KidStore, Depends(get_kid_store)],
) -> dict[str, object]:
    """Coach-only rotation of the team code and the coach PIN.

    Re-authenticates with the current PIN even though the caller already holds
    a valid coach token, so a borrowed browser cannot silently change the PIN.
    """
    if payload.team_code is None and payload.coach_pin is None:
        raise ApiError(
            422, "NOTHING_TO_CHANGE", "Give a new team code or coach PIN."
        )
    if not verify_coach_pin(settings, auth, payload.current_pin):
        raise ApiError(
            401, "UNAUTHORIZED", "The current coach PIN did not match."
        )

    # Validate both inputs before writing either, so a rejected PIN cannot
    # leave a rotated team code behind.
    code: str | None = None
    if payload.team_code is not None:
        try:
            code = validate_team_code(
                payload.team_code,
                current=(
                    None
                    if auth.team_code_rotated()
                    else settings.team_code
                ),
            )
        except ValueError as error:
            raise ApiError(422, "INVALID_TEAM_CODE", str(error)) from error
    pin: str | None = None
    if payload.coach_pin is not None:
        try:
            pin = validate_coach_pin(
                payload.coach_pin, current=payload.current_pin
            )
        except ValueError as error:
            raise ApiError(422, "INVALID_COACH_PIN", str(error)) from error

    changes: dict[str, bool] = {}
    if code is not None:
        try:
            rotated = kid_store.set_team_code(settings.team_name, code)
        except Exception as error:  # noqa: BLE001 - surface as a clean 503
            raise ApiError(
                503,
                "TEAM_CODE_UNAVAILABLE",
                "The team code could not be changed.",
            ) from error
        if not rotated:
            raise ApiError(
                409,
                "TEAM_NOT_FOUND",
                "This team is not in the local store yet.",
            )
        try:
            auth.mark_team_code_rotated()
        except CoachAuthError as error:
            raise ApiError(
                503,
                "COACH_AUTH_UNAVAILABLE",
                "The team code changed but its marker did not save.",
            ) from error
        changes["team_code"] = True

    if pin is not None:
        try:
            auth.set_pin_hash(hash_new_pin(pin))
            auth.bump_epoch()
        except CoachAuthError as error:
            raise ApiError(
                503,
                "COACH_AUTH_UNAVAILABLE",
                "The coach PIN could not be saved.",
            ) from error
        changes["coach_pin"] = True
        # Changing the PIN bumps the token epoch; reissue so this coach
        # stays signed in while every other coach token dies.
        _issue_token_cookie(response, request, auth)

    return {**credential_state(settings, auth), "changed": changes}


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


class ReviewUpdate(BaseModel):
    action: Literal["save", "skip"]
    accuracy: Literal[0, 1, 2] | None = None
    relevancy: Literal[0, 1, 2] | None = None
    reason: str | None = Field(default=None, max_length=32)
    note: str | None = Field(default=None, max_length=2000)


class TraceFiltersBody(BaseModel):
    harness: str | None = None
    phase: str | None = None
    status: str | None = None
    thumbs: str | None = None
    review: str | None = None
    from_ms: int | None = None
    before_ms: int | None = None


class BulkDeleteRequest(BaseModel):
    scope: Literal["filter", "all"]
    filters: TraceFiltersBody = Field(default_factory=TraceFiltersBody)
    confirm: str | None = None


def _filters(
    harness: str | None,
    phase: str | None,
    status: str | None,
    thumbs: str | None,
    review: str | None,
    from_ms: int | None,
    before_ms: int | None,
) -> TraceFilters:
    if status is not None and status not in STATUSES:
        raise ApiError(422, "INVALID_FILTER", "Unknown status filter.")
    if review is not None and review not in REVIEW_STATES:
        raise ApiError(422, "INVALID_FILTER", "Unknown review filter.")
    if thumbs is not None and thumbs not in THUMB_FILTERS:
        raise ApiError(422, "INVALID_FILTER", "Unknown thumbs filter.")
    return TraceFilters(
        harness=harness,
        phase=phase,
        status=status,
        thumbs=thumbs,
        review=review,
        from_ms=from_ms,
        before_ms=before_ms,
    )


def _store_error(error: Exception) -> ApiError:
    if isinstance(error, TraceStoreBusy):
        return ApiError(
            503,
            "TRACE_STORE_BUSY",
            "The trace store is busy. Try again in a moment.",
        )
    if isinstance(error, TraceCursorError):
        return ApiError(
            422, "INVALID_CURSOR", "That page link is not valid."
        )
    return ApiError(500, "TRACE_STORE_ERROR", "The trace store failed.")


@router.get("/traces")
def get_traces(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    harness: str | None = None,
    phase: str | None = None,
    status: str | None = None,
    thumbs: str | None = None,
    review: str | None = None,
    from_ms: int | None = Query(default=None),
    before_ms: int | None = Query(default=None),
    cursor: str | None = None,
    view: Literal["queue", "all"] = "queue",
) -> dict[str, object]:
    filters = _filters(
        harness, phase, status, thumbs, review, from_ms, before_ms
    )
    try:
        return list_traces(
            settings.data_dir / "assistance-traces.sqlite3",
            filters,
            retention_days=settings.chat_retention_days,
            queue=view == "queue",
            cursor=cursor,
        )
    except (TraceStoreBusy, TraceCursorError) as error:
        raise _store_error(error) from error


@router.get("/traces/{request_id}")
def get_trace_detail(
    request_id: str,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    try:
        run = get_trace(
            settings.data_dir / "assistance-traces.sqlite3", request_id
        )
    except TraceStoreBusy as error:
        raise _store_error(error) from error
    if run is None:
        raise ApiError(404, "NOT_FOUND", "That run is not available.")
    return run


@router.put("/traces/{request_id}/review")
def put_review(
    request_id: str,
    payload: ReviewUpdate,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    if payload.reason is not None and payload.reason not in REASONS:
        raise ApiError(422, "INVALID_REASON", "Unknown reason tag.")
    if payload.action == "skip" and payload.reason is None:
        raise ApiError(
            422, "REASON_REQUIRED", "Pick a reason before skipping."
        )
    try:
        result = save_review(
            settings.data_dir / "assistance-traces.sqlite3",
            request_id,
            action=payload.action,
            accuracy=payload.accuracy,
            relevancy=payload.relevancy,
            reason=payload.reason,
            note=payload.note,
        )
    except TraceStoreBusy as error:
        raise _store_error(error) from error
    if result is None:
        raise ApiError(
            409,
            "RUN_GONE",
            "That run was removed by retention or another coach.",
        )
    return result


@router.delete("/traces/{request_id}")
def delete_trace(
    request_id: str,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    try:
        counts = delete_run(
            settings.data_dir / "assistance-traces.sqlite3", request_id
        )
    except TraceStoreBusy as error:
        raise _store_error(error) from error
    if counts is None:
        raise ApiError(404, "NOT_FOUND", "That run is not available.")
    return {"deleted": counts}


@router.post("/traces/delete")
def delete_trace_bulk(
    payload: BulkDeleteRequest,
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    if payload.scope == "all" and payload.confirm != "DELETE":
        raise ApiError(
            422,
            "CONFIRM_REQUIRED",
            "Type DELETE to remove every trace.",
        )
    filters = _filters(
        payload.filters.harness,
        payload.filters.phase,
        payload.filters.status,
        payload.filters.thumbs,
        payload.filters.review,
        payload.filters.from_ms,
        payload.filters.before_ms,
    )
    try:
        counts = delete_traces(
            settings.data_dir / "assistance-traces.sqlite3",
            filters,
            retention_days=settings.chat_retention_days,
            scope=payload.scope,
        )
    except TraceStoreBusy as error:
        raise _store_error(error) from error
    return {"deleted": counts}


class ExportRequest(BaseModel):
    filters: TraceFiltersBody = Field(default_factory=TraceFiltersBody)


@router.post("/datasets/export")
def export_dataset(
    _coach: Annotated[None, Depends(require_coach)],
    settings: Annotated[Settings, Depends(get_settings)],
    payload: ExportRequest | None = None,
) -> dict[str, object]:
    body = payload or ExportRequest()
    filters = _filters(
        body.filters.harness,
        body.filters.phase,
        body.filters.status,
        body.filters.thumbs,
        body.filters.review,
        body.filters.from_ms,
        body.filters.before_ms,
    )
    try:
        result = build_dataset(
            settings.data_dir / "assistance-traces.sqlite3",
            filters=filters,
            retention_days=settings.chat_retention_days,
        )
    except ExportError as error:
        raise ApiError(
            400, "EXPORT_FAILED", str(error) or "The export failed."
        ) from error
    except TraceStoreBusy as error:
        raise _store_error(error) from error
    manifest = result.manifest
    return {
        "path": str(result.directory),
        "dataset_version": manifest["dataset_version"],
        "record_count": manifest["record_count"],
        "contains_content": manifest["contains_content"],
        "record_hash_root": manifest["record_hash_root"],
        "created_at": manifest["created_at"],
    }
