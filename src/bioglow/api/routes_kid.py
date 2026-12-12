"""Kid entry, avatar selection, visitor mode, and session restore."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from bioglow.api.auth import KidStore, Mode, Principal
from bioglow.api.deps import (
    KID_COOKIE,
    get_kid_store,
    get_principal,
    get_project_store,
    get_session_token,
    get_settings,
    require_member,
)
from bioglow.api.errors import ApiError
from bioglow.api.rate_limit import check_anon_rate
from bioglow.config import Settings
from bioglow.media.memory import ProjectStore

router = APIRouter(prefix="/api", tags=["kid"])

SESSION_MAX_AGE = 12 * 60 * 60


class EnterRequest(BaseModel):
    team_code: str = Field(min_length=1, max_length=64)
    visitor: bool = False
    mode: Literal["sprout", "builder"] | None = None


class SelectMemberRequest(BaseModel):
    member_id: str = Field(min_length=1, max_length=128)


class VisitorRequest(BaseModel):
    mode: Literal["sprout", "builder"] = "builder"


def _set_session_cookie(
    request: Request, response: Response, token: str
) -> None:
    response.set_cookie(
        KID_COOKIE,
        token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        path="/",
    )


def _public(
    principal: Principal,
    store: KidStore,
    *,
    include_avatars: bool = False,
) -> dict[str, Any]:
    body = principal.to_public()
    if include_avatars:
        body["avatars"] = [
            member.to_public() for member in store.list_members(principal.team.id)
        ]
    return body


@router.post("/enter")
def enter(
    payload: EnterRequest,
    request: Request,
    response: Response,
    store: Annotated[KidStore, Depends(get_kid_store)],
) -> dict[str, Any]:
    team = store.team_for_code(payload.team_code)
    if team is None:
        raise ApiError(
            401,
            "UNAUTHORIZED",
            "That code didn't work. Ask your coach.",
        )
    if payload.visitor:
        selected_mode: Mode = payload.mode or "builder"
        token = store.create_visitor_session(team.id, selected_mode)
        principal = store.principal_for_token(token)
        if principal is None:
            raise ApiError(500, "INTERNAL", "Could not start the visitor session.")
        _set_session_cookie(request, response, token)
        return _public(principal, store)
    token = store.create_pending_session(team.id)
    principal = store.principal_for_token(token)
    if principal is None:
        raise ApiError(500, "INTERNAL", "Could not start the team session.")
    _set_session_cookie(request, response, token)
    return _public(principal, store, include_avatars=True)


@router.post("/visitor")
def start_visitor(
    payload: VisitorRequest,
    request: Request,
    response: Response,
    store: Annotated[KidStore, Depends(get_kid_store)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, Any]:
    """Start a guest session without the team code.

    Visitors can open session boards, games, and builds. Avatars, profiles,
    projects, and coach surfaces stay behind the team code and PIN.
    """
    client_key = request.client.host if request.client else "unknown"
    check_anon_rate(client_key)
    team = store.team_by_name(settings.team_name) or store.first_team()
    if team is None:
        raise ApiError(
            409, "NOT_READY", "The team is not set up yet."
        )
    store.prune_expired_sessions()
    token = store.create_visitor_session(team.id, payload.mode)
    principal = store.principal_for_token(token)
    if principal is None:
        raise ApiError(
            500, "INTERNAL", "Could not start the visitor session."
        )
    _set_session_cookie(request, response, token)
    return _public(principal, store)


@router.post("/select-member")
def select_member(
    payload: SelectMemberRequest,
    request: Request,
    principal: Annotated[Principal, Depends(get_principal)],
    store: Annotated[KidStore, Depends(get_kid_store)],
) -> dict[str, Any]:
    if principal.account_kind == "visitor":
        raise ApiError(
            403,
            "FORBIDDEN",
            "Visitors do not use team avatars.",
        )
    token = get_session_token(request)
    if token is None:
        raise ApiError(401, "UNAUTHORIZED", "Enter the team code again.")
    updated = store.bind_member(token, payload.member_id)
    if updated is None:
        raise ApiError(
            404,
            "NOT_FOUND",
            "That avatar is not available for this team.",
        )
    return _public(updated, store)


@router.post("/enter/visitor")
def enter_visitor(
    payload: VisitorRequest,
    request: Request,
    principal: Annotated[Principal, Depends(get_principal)],
    store: Annotated[KidStore, Depends(get_kid_store)],
) -> dict[str, Any]:
    if principal.account_kind == "member":
        raise ApiError(
            403,
            "FORBIDDEN",
            "This session is already signed in as a team member.",
        )
    token = get_session_token(request)
    if token is None:
        raise ApiError(401, "UNAUTHORIZED", "Enter the team code again.")
    updated = store.bind_visitor(token, payload.mode)
    if updated is None:
        raise ApiError(401, "UNAUTHORIZED", "Enter the team code again.")
    return _public(updated, store)


@router.get("/session")
def session(
    principal: Annotated[Principal, Depends(get_principal)],
    store: Annotated[KidStore, Depends(get_kid_store)],
) -> dict[str, Any]:
    return _public(
        principal,
        store,
        include_avatars=principal.account_kind == "pending",
    )


@router.get("/avatars")
def avatars(
    principal: Annotated[Principal, Depends(get_principal)],
    store: Annotated[KidStore, Depends(get_kid_store)],
) -> dict[str, Any]:
    if principal.account_kind == "visitor":
        raise ApiError(
            403,
            "FORBIDDEN",
            "Visitors cannot open the team avatar list.",
        )
    return {
        "avatars": [
            member.to_public() for member in store.list_members(principal.team.id)
        ]
    }


@router.get("/profile")
def profile(
    principal: Annotated[Principal, Depends(require_member)],
) -> dict[str, Any]:
    assert principal.member is not None
    return {
        "member": principal.member.to_public(),
        "interests": list(principal.member.interests),
    }


@router.get("/projects")
def projects(
    principal: Annotated[Principal, Depends(require_member)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> dict[str, Any]:
    del principal
    return {
        "projects": [
            record.to_public() for record in store.list_projects()
        ]
    }


@router.post("/exit")
def exit_session(
    request: Request,
    response: Response,
    store: Annotated[KidStore, Depends(get_kid_store)],
) -> dict[str, str]:
    token = get_session_token(request)
    if token:
        store.delete_session(token)
    response.delete_cookie(
        KID_COOKIE,
        path="/",
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )
    return {"status": "ok"}
