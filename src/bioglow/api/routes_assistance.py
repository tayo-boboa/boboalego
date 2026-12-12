"""Grounded curriculum assistance endpoints for session slides."""

from __future__ import annotations

import time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from bioglow.api.auth import Principal
from bioglow.api.deps import (
    get_assistance_runtime,
    get_settings,
    require_kid,
)
from bioglow.api.errors import ApiError
from bioglow.api.rate_limit import check_rate
from bioglow.assistance_registry import canonical_json
from bioglow.assistance_trace import (
    AssistanceRuntime,
    principal_keys,
    redact_text,
)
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
    conversation_id: str | None = Field(default=None, max_length=64)


class BuildAskRequest(BaseModel):
    build_id: str = Field(min_length=1, max_length=160)
    page: int = Field(ge=1, le=200)
    message: str = Field(min_length=1, max_length=600)
    audience: Literal["student", "facilitator"] = "student"
    age_mode: Literal["sprout", "builder"] = "builder"
    hint_level: int = Field(default=0, ge=0, le=3)
    history: list[HistoryTurn] = Field(default_factory=list, max_length=8)
    conversation_id: str | None = Field(default=None, max_length=64)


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
    principal: Annotated[Principal, Depends(require_kid)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
    audience: Literal["student", "facilitator"] = "student",
    age_mode: Literal["sprout", "builder"] = "builder",
    conversation_id: str | None = None,
) -> dict[str, object]:
    brief = _brief_or_404(number, slide)
    run = runtime.begin(
        principal=principal,
        harness_id="slide-helper",
        phase="starter",
        route="/api/sessions/{number}/slides/{slide}/assistance",
        method="GET",
        input_text=canonical_json(
            {
                "session": number,
                "slide": slide,
                "audience": audience,
                "age_mode": age_mode,
            }
        ),
        conversation_id=conversation_id,
        audience=audience,
        age_mode=age_mode,
    )
    starter = starter_message(brief, audience=audience, age_mode=age_mode)
    payload: dict[str, object] = {
        "brief": public_brief(brief),
        "suggestions": list(suggested_prompts(brief, audience=audience)),
        "starter": starter,
    }
    return run.finish(
        payload,
        response,
        status="answered",
        generation_mode="deterministic",
        output_text=starter if isinstance(starter, str) else "",
        evidence={
            "session_number": number,
            "slide_number": slide,
            "role": brief.role,
        },
        citations=list(brief.citations),
    )


@router.post("/assistance/curriculum")
def ask_curriculum(
    payload: CurriculumAskRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    settings: Annotated[Settings, Depends(get_settings)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    check_rate(principal)
    brief = _brief_or_404(payload.session, payload.slide)
    run = runtime.begin(
        principal=principal,
        harness_id="slide-helper",
        phase="chat",
        route="/api/assistance/curriculum",
        method="POST",
        input_text=payload.message,
        conversation_id=payload.conversation_id,
        audience=payload.audience,
        age_mode=payload.age_mode,
        hint_level=payload.hint_level,
        modality="text",
    )
    history = tuple(
        {"role": turn.role, "text": turn.text} for turn in payload.history
    )
    deterministic_started = time.perf_counter()
    deterministic = answer_curriculum_question(
        brief,
        payload.message,
        audience=payload.audience,
        age_mode=payload.age_mode,
        hint_level=payload.hint_level,
        history=history,
    )
    deterministic_ms = int(
        (time.perf_counter() - deterministic_started) * 1000
    )
    attempts: list[dict[str, object]] = []
    outcome: dict[str, str] = {}
    model_ms: int | None = None
    if settings.offline or deterministic.intent == "refusal":
        reply = deterministic
        generation_mode = (
            "offline" if settings.offline else "deterministic"
        )
    else:
        model_started = time.perf_counter()
        reply = generate_with_fallback(
            build_curriculum_generator(settings),
            brief,
            payload.message,
            audience=payload.audience,
            age_mode=payload.age_mode,
            hint_level=payload.hint_level,
            fallback=deterministic,
            history=history,
            attempts=attempts,
            outcome=outcome,
        )
        model_ms = int((time.perf_counter() - model_started) * 1000)
        generation_mode = "auto"
    refused = reply.intent == "refusal" or (
        reply.safety_category is not None
    )
    if refused:
        fallback_used: bool | None = False
        fallback_reason: str | None = "refusal"
    elif settings.offline:
        fallback_used = True
        fallback_reason = "offline"
    else:
        fallback_used = reply.provider == "guide"
        fallback_reason = (
            outcome.get("fallback_reason") if fallback_used else None
        )
    body: dict[str, object] = {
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
    return run.finish(
        body,
        response,
        status="refused" if refused else "answered",
        generation_mode=generation_mode,
        output_text=reply.text,
        provider=reply.provider,
        model=reply.model,
        fallback_used=fallback_used,
        fallback_reason=fallback_reason,
        safety_category=reply.safety_category,
        intent=reply.intent,
        intent_source="rule",
        evidence={
            "session_number": payload.session,
            "slide_number": payload.slide,
            "role": reply.role,
            "hint_level": reply.hint_level,
        },
        citations=(
            list(reply.citations) if payload.audience == "facilitator" else []
        ),
        attempts=attempts,
        deterministic_ms=deterministic_ms,
        model_ms=model_ms,
    )


@router.get("/builds/{build_id}/pages/{page}/assistance")
def build_assistance(
    build_id: str,
    page: int,
    principal: Annotated[Principal, Depends(require_kid)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
    audience: Literal["student", "facilitator"] = "student",
    age_mode: Literal["sprout", "builder"] = "builder",
    conversation_id: str | None = None,
) -> dict[str, object]:
    brief = _build_brief_or_404(build_id, page)
    run = runtime.begin(
        principal=principal,
        harness_id="build-helper",
        phase="starter",
        route="/api/builds/{build_id}/pages/{page}/assistance",
        method="GET",
        input_text=canonical_json(
            {
                "build_id": build_id,
                "page": page,
                "audience": audience,
                "age_mode": age_mode,
            }
        ),
        conversation_id=conversation_id,
        audience=audience,
        age_mode=age_mode,
    )
    starter = build_starter_message(
        brief, audience=audience, age_mode=age_mode
    )
    payload: dict[str, object] = {
        "brief": public_build_brief(brief),
        "suggestions": list(
            build_suggested_prompts(brief, audience=audience)
        ),
        "starter": starter,
    }
    return run.finish(
        payload,
        response,
        status="answered",
        generation_mode="deterministic",
        output_text=starter if isinstance(starter, str) else "",
        evidence={
            "build_id": build_id,
            "page_number": page,
            "role": build_role_label(brief),
        },
        citations=list(brief.citations),
    )


@router.post("/assistance/build")
def ask_build(
    payload: BuildAskRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    settings: Annotated[Settings, Depends(get_settings)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    check_rate(principal)
    brief = _build_brief_or_404(payload.build_id, payload.page)
    run = runtime.begin(
        principal=principal,
        harness_id="build-helper",
        phase="chat",
        route="/api/assistance/build",
        method="POST",
        input_text=payload.message,
        conversation_id=payload.conversation_id,
        audience=payload.audience,
        age_mode=payload.age_mode,
        hint_level=payload.hint_level,
        modality="text",
    )
    history = tuple(
        {"role": turn.role, "text": turn.text} for turn in payload.history
    )
    deterministic_started = time.perf_counter()
    deterministic = answer_build_question(
        brief,
        payload.message,
        audience=payload.audience,
        age_mode=payload.age_mode,
        hint_level=payload.hint_level,
        history=history,
    )
    deterministic_ms = int(
        (time.perf_counter() - deterministic_started) * 1000
    )
    attempts: list[dict[str, object]] = []
    outcome: dict[str, str] = {}
    model_ms: int | None = None
    if settings.offline or deterministic.intent == "refusal":
        reply = deterministic
        generation_mode = (
            "offline" if settings.offline else "deterministic"
        )
    else:
        model_started = time.perf_counter()
        reply = generate_with_fallback(
            build_curriculum_generator(settings),
            brief,
            payload.message,
            audience=payload.audience,
            age_mode=payload.age_mode,
            hint_level=payload.hint_level,
            fallback=deterministic,
            history=history,
            attempts=attempts,
            outcome=outcome,
        )
        model_ms = int((time.perf_counter() - model_started) * 1000)
        generation_mode = "auto"
    refused = reply.intent == "refusal" or (
        reply.safety_category is not None
    )
    if refused:
        fallback_used: bool | None = False
        fallback_reason: str | None = "refusal"
    elif settings.offline:
        fallback_used = True
        fallback_reason = "offline"
    else:
        fallback_used = reply.provider == "guide"
        fallback_reason = (
            outcome.get("fallback_reason") if fallback_used else None
        )
    body: dict[str, object] = {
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
    return run.finish(
        body,
        response,
        status="refused" if refused else "answered",
        generation_mode=generation_mode,
        output_text=reply.text,
        provider=reply.provider,
        model=reply.model,
        fallback_used=fallback_used,
        fallback_reason=fallback_reason,
        safety_category=reply.safety_category,
        intent=reply.intent,
        intent_source="rule",
        evidence={
            "build_id": payload.build_id,
            "page_number": payload.page,
            "role": reply.role,
            "hint_level": reply.hint_level,
        },
        citations=(
            list(reply.citations) if payload.audience == "facilitator" else []
        ),
        attempts=attempts,
        deterministic_ms=deterministic_ms,
        model_ms=model_ms,
    )


class FeedbackRequest(BaseModel):
    value: Literal["up", "down"]
    note: str | None = Field(default=None, max_length=200)


_FEEDBACK_VALUE = {"up": 1, "down": 0}
_FEEDBACK_SOURCE = "child"


def _feedback_owner(
    principal: Principal,
    runtime: AssistanceRuntime,
) -> tuple[str, str | None]:
    _, member_key, session_key = principal_keys(runtime, principal)
    return session_key, member_key


def _feedback_failure(outcome: str) -> ApiError:
    if outcome == "unavailable":
        return ApiError(
            409,
            "CAPTURE_OFF",
            "Feedback is unavailable while evaluation capture is off.",
        )
    if outcome == "error":
        return ApiError(
            503,
            "FEEDBACK_UNAVAILABLE",
            "That did not save. Try again in a moment.",
        )
    return ApiError(
        404,
        "NOT_FOUND",
        "That answer is no longer available.",
    )


@router.put("/assistance/feedback/{request_id}")
def put_feedback(
    request_id: str,
    payload: FeedbackRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    check_rate(principal)
    session_key, member_key = _feedback_owner(principal, runtime)
    note: str | None = None
    if payload.note is not None:
        # The note is the child's own words: always redact, always cap, and
        # never store raw text.
        note = redact_text(payload.note).text.strip()[:140]
    outcome = runtime.set_feedback(
        run_id=request_id,
        source=_FEEDBACK_SOURCE,
        value=_FEEDBACK_VALUE[payload.value],
        session_key=session_key,
        member_key=member_key,
        note=note,
    )
    if outcome != "ok":
        raise _feedback_failure(outcome)
    return {
        "request_id": request_id,
        "value": payload.value,
        "note": runtime.feedback_note(
            run_id=request_id, source=_FEEDBACK_SOURCE
        ),
        "source": _FEEDBACK_SOURCE,
    }


@router.delete("/assistance/feedback/{request_id}")
def delete_feedback(
    request_id: str,
    principal: Annotated[Principal, Depends(require_kid)],
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    check_rate(principal)
    session_key, member_key = _feedback_owner(principal, runtime)
    outcome = runtime.clear_feedback(
        run_id=request_id,
        source=_FEEDBACK_SOURCE,
        session_key=session_key,
        member_key=member_key,
    )
    if outcome != "ok":
        raise _feedback_failure(outcome)
    return {
        "request_id": request_id,
        "value": None,
        "source": _FEEDBACK_SOURCE,
    }
