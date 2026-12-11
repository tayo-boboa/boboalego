"""Minimal coach PIN entry for the web shell.

The full coach dashboard and rate limiting arrive with T-029. This route exists
so the entry screen can keep the coach gear functional without exposing an
unfinished admin surface.
"""

from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from bioglow.api.deps import COACH_COOKIE, get_settings
from bioglow.api.errors import ApiError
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
