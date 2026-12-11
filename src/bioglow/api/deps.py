"""Shared dependencies for kid and coach routes."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from bioglow.api.auth import KidStore, Principal
from bioglow.api.errors import ApiError
from bioglow.config import Settings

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


def get_session_token(request: Request) -> str | None:
    return request.cookies.get(KID_COOKIE)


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
