"""Shared dependencies for kid and coach routes."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request, Response

from bioglow.api.auth import KidStore, Principal
from bioglow.api.errors import ApiError
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.coach_auth import (
    COACH_TOKEN_TTL_SECONDS,
    CoachAuth,
    CoachAuthError,
)
from bioglow.config import Settings
from bioglow.media.memory import ProjectStore

KID_COOKIE = "bioglow_session"
COACH_COOKIE = "bioglow_coach"


def get_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def get_kid_store(request: Request) -> KidStore:
    store: KidStore | None = request.app.state.kid_store
    if store is None:
        settings = request.app.state.settings
        store = KidStore(settings.db_path, settings.team_name, settings.team_code)
        request.app.state.kid_store = store
    return store


def get_project_store(
    request: Request,
    kid_store: Annotated[KidStore, Depends(get_kid_store)],
) -> ProjectStore:
    store: ProjectStore | None = getattr(
        request.app.state, "project_store", None
    )
    if store is None:
        settings = request.app.state.settings
        team = kid_store.team_for_code(settings.team_code)
        names = (
            tuple(
                member.nickname
                for member in kid_store.list_members(team.id)
            )
            if team is not None
            else ()
        )
        store = ProjectStore(
            db_path=settings.data_dir / "projects.sqlite3",
            media_dir=settings.media_dir,
            known_names=names,
        )
        request.app.state.project_store = store
    return store


def get_assistance_runtime(request: Request) -> AssistanceRuntime:
    runtime: AssistanceRuntime | None = getattr(
        request.app.state, "assistance_runtime", None
    )
    if runtime is None:
        runtime = AssistanceRuntime.from_settings(request.app.state.settings)
        request.app.state.assistance_runtime = runtime
    return runtime


def get_session_token(request: Request) -> str | None:
    return request.cookies.get(KID_COOKIE)


def get_coach_auth(request: Request) -> CoachAuth:
    auth: CoachAuth | None = getattr(
        request.app.state, "coach_auth", None
    )
    if auth is None:
        settings = request.app.state.settings
        auth = CoachAuth(
            settings.db_path, settings.data_dir / "coach-auth.key"
        )
        request.app.state.coach_auth = auth
    return auth


def require_coach(request: Request, response: Response) -> None:
    token = request.cookies.get(COACH_COOKIE)
    if token is None:
        raise ApiError(
            403,
            "FORBIDDEN",
            "Coach sign-in is required for that action.",
        )
    auth = get_coach_auth(request)
    if not auth.verify_token(token):
        raise ApiError(
            403,
            "COACH_EXPIRED",
            "Your coach sign-in expired. Enter the PIN again.",
        )
    # Sliding 15-minute idle window: an active coach keeps the session, an
    # inactive one expires. Refreshing is best effort and never blocks.
    try:
        fresh = auth.issue_token()
    except CoachAuthError:
        return
    response.set_cookie(
        COACH_COOKIE,
        fresh,
        max_age=COACH_TOKEN_TTL_SECONDS,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        path="/",
    )


def get_principal(
    request: Request,
    store: Annotated[KidStore, Depends(get_kid_store)],
) -> Principal:
    token = get_session_token(request)
    if not token:
        raise ApiError(
            401,
            "UNAUTHORIZED",
            "Enter the team code to start.",
        )
    principal = store.principal_for_token(token)
    if principal is None:
        raise ApiError(
            401,
            "UNAUTHORIZED",
            "Your session has ended. Enter the team code again.",
        )
    return principal


def require_member(
    principal: Annotated[Principal, Depends(get_principal)],
) -> Principal:
    if principal.account_kind == "pending":
        raise ApiError(403, "FORBIDDEN", "Choose an avatar first.")
    if principal.account_kind != "member":
        raise ApiError(
            403,
            "FORBIDDEN",
            "Visitors can explore sessions and builds, but not team profiles or saved work.",
        )
    return principal


def require_kid(
    principal: Annotated[Principal, Depends(get_principal)],
) -> Principal:
    if principal.account_kind == "pending":
        raise ApiError(403, "FORBIDDEN", "Choose an avatar first.")
    return principal
