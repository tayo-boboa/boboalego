"""Grounded curriculum assistance endpoints for session slides."""

from __future__ import annotations

from collections import defaultdict
from time import monotonic
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from bioglow.api.auth import Principal
from bioglow.api.deps import get_settings, require_kid
from bioglow.api.errors import ApiError
from bioglow.assistant_generator import (
    build_curriculum_generator,
    generate_with_fallback,
)
from bioglow.build_assistant import (
    BuildPageBrief,
    answer_build_question,
    build_page_brief,
)
from bioglow.build_assistant import (
    public_brief as public_build_brief,
)
from bioglow.build_assistant import (
    role_label as build_role_label,
)
from bioglow.build_assistant import (
    starter_message as build_starter_message,
)
from bioglow.build_assistant import (
    suggested_prompts as build_suggested_prompts,
)
from bioglow.config import Settings
from bioglow.curriculum_assistant import (
    SlideBrief,
    answer_curriculum_question,
    build_slide_brief,
    public_brief,
    starter_message,
    suggested_prompts,
)

router = APIRouter(prefix="/api", tags=["assistance"])

RATE_LIMIT = 30
RATE_WINDOW_SECONDS = 60.0
_HITS: dict[str, list[float]] = defaultdict(list)


class HistoryTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=1200)


class CurriculumAskRequest(BaseModel):
    session: int = Field(ge=1, le=10)
    slide: int = Field(ge=1, le=60)
    message: str = Field(min_length=1, max_length=600)
    audience: Literal["student", "facilitator"] = "student"
    age_mode: Literal["sprout", "builder"] = "builder"
    hint_level: int = Field(default=0, ge=0, le=3)
    history: list[HistoryTurn] = Field(default_factory=list, max_length=8)


class BuildAskRequest(BaseModel):
    build_id: str = Field(min_length=1, max_length=160)
    page: int = Field(ge=1, le=200)
    message: str = Field(min_length=1, max_length=600)
    audience: Literal["student", "facilitator"] = "student"
    age_mode: Literal["sprout", "builder"] = "builder"
    hint_level: int = Field(default=0, ge=0, le=3)
    history: list[HistoryTurn] = Field(default_factory=list, max_length=8)


def _check_rate(principal: Principal) -> None:
    now = monotonic()
    hits = [
        stamp
        for stamp in _HITS[principal.session_id]
        if now - stamp < RATE_WINDOW_SECONDS
    ]
    if len(hits) >= RATE_LIMIT:
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Too many questions at once. Take a breath and try again in a minute.",
        )
    hits.append(now)
    _HITS[principal.session_id] = hits


def _brief_or_404(session: int, slide: int) -> SlideBrief:
    brief = build_slide_brief(session, slide)
    if brief is None:
        raise ApiError(
            404,
            "NOT_FOUND",
            "That slide is not available for the curriculum helper.",
        )
    return brief


def _build_brief_or_404(build_id: str, page: int) -> BuildPageBrief:
    brief = build_page_brief(build_id, page)
    if brief is None:
        raise ApiError(
            404,
            "NOT_FOUND",
            "That build page is not available for the build helper.",
        )
    return brief


@router.get("/sessions/{number}/slides/{slide}/assistance")
def slide_assistance(
    number: int,
    slide: int,
    _principal: Annotated[Principal, Depends(require_kid)],
    audience: Literal["student", "facilitator"] = "student",
    age_mode: Literal["sprout", "builder"] = "builder",
) -> dict[str, object]:
    brief = _brief_or_404(number, slide)
    return {
        "brief": public_brief(brief),
        "suggestions": list(suggested_prompts(brief, audience=audience)),
        "starter": starter_message(
            brief, audience=audience, age_mode=age_mode
        ),
    }


@router.post("/assistance/curriculum")
def ask_curriculum(
    payload: CurriculumAskRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    _check_rate(principal)
    brief = _brief_or_404(payload.session, payload.slide)
    deterministic = answer_curriculum_question(
        brief,
        payload.message,
        audience=payload.audience,
        age_mode=payload.age_mode,
        hint_level=payload.hint_level,
        history=tuple(
            {"role": turn.role, "text": turn.text} for turn in payload.history
        ),
    )
    if deterministic.intent == "refusal":
        reply = deterministic
    else:
        reply = generate_with_fallback(
            build_curriculum_generator(settings),
            brief,
            payload.message,
            audience=payload.audience,
            age_mode=payload.age_mode,
            hint_level=payload.hint_level,
            fallback=deterministic,
            history=tuple(
                {"role": turn.role, "text": turn.text}
                for turn in payload.history
            ),
        )
    return {
        "reply": reply.text,
        "suggestions": list(reply.suggestions),
        "hint_level": reply.hint_level,
        "intent": reply.intent,
        "role": reply.role,
        "role_label": brief.role_label,
        "audience": reply.audience,
        "provider": reply.provider,
        "citations": (
            list(reply.citations) if payload.audience == "facilitator" else []
        ),
        "safety": reply.safety_category,
    }


@router.get("/builds/{build_id}/pages/{page}/assistance")
def build_assistance(
    build_id: str,
    page: int,
    _principal: Annotated[Principal, Depends(require_kid)],
    audience: Literal["student", "facilitator"] = "student",
    age_mode: Literal["sprout", "builder"] = "builder",
) -> dict[str, object]:
    brief = _build_brief_or_404(build_id, page)
    return {
        "brief": public_build_brief(brief),
        "suggestions": list(
            build_suggested_prompts(brief, audience=audience)
        ),
        "starter": build_starter_message(
            brief, audience=audience, age_mode=age_mode
        ),
    }


@router.post("/assistance/build")
def ask_build(
    payload: BuildAskRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    _check_rate(principal)
    brief = _build_brief_or_404(payload.build_id, payload.page)
    history = tuple(
        {"role": turn.role, "text": turn.text} for turn in payload.history
    )
    deterministic = answer_build_question(
        brief,
        payload.message,
        audience=payload.audience,
        age_mode=payload.age_mode,
        hint_level=payload.hint_level,
        history=history,
    )
    if deterministic.intent == "refusal":
        reply = deterministic
    else:
        reply = generate_with_fallback(
            build_curriculum_generator(settings),
            brief,
            payload.message,
            audience=payload.audience,
            age_mode=payload.age_mode,
            hint_level=payload.hint_level,
            fallback=deterministic,
            history=history,
        )
    return {
        "reply": reply.text,
        "suggestions": list(reply.suggestions),
        "hint_level": reply.hint_level,
        "intent": reply.intent,
        "role": reply.role,
        "role_label": build_role_label(brief),
        "audience": reply.audience,
        "provider": reply.provider,
        "citations": (
            list(reply.citations) if payload.audience == "facilitator" else []
        ),
        "safety": reply.safety_category,
    }
