"""Grounded Ask answers for typed or browser-transcribed questions.

The browser owns speech recognition and speech synthesis. This endpoint only
receives text, so audio is never uploaded or written to disk.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field, field_validator

from bioglow.answer_builder import answer_question
from bioglow.api.auth import Principal
from bioglow.api.deps import (
    get_assistance_runtime,
    get_project_store,
    require_kid,
)
from bioglow.api.rate_limit import check_rate
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.assistant_safety import redact_reply, screen_message, validate_reply
from bioglow.media.memory import ProjectStore, project_summary
from bioglow.orchestrator import RoutedRequest, route_request

router = APIRouter(prefix="/api/voice", tags=["voice"])

AgeMode = Literal["sprout", "builder"]
AskStatus = Literal["answered", "candidates", "refused"]

FALLBACK = "I don't know that yet. Ask your coach."
CANDIDATE_PROMPT = "I found a few things. Which one do you mean?"
TAP_QUESTIONS = (
    "What is biodiversity?",
    "What is a sensor?",
    "What is a habitat?",
    "What is a wildlife biologist?",
)
_INTERNAL_MARK = re.compile(r"\[[^\]]+\]")
_BULLET = re.compile(r"^(?:[-*•]|\d+[.)])\s*")
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "can",
        "do",
        "does",
        "for",
        "how",
        "i",
        "in",
        "is",
        "it",
        "me",
        "my",
        "of",
        "on",
        "or",
        "the",
        "to",
        "we",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "you",
    }
)


class AskRequest(BaseModel):
    message: str = Field(min_length=1, max_length=600)
    age_mode: AgeMode | None = None
    session_number: int | None = Field(default=None, ge=1, le=10)
    conversation_id: str | None = Field(default=None, max_length=64)

    @field_validator("message")
    @classmethod
    def _message_not_blank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("Ask a question first.")
        return text


def _lines(text: str) -> list[str]:
    cleaned = _INTERNAL_MARK.sub("", text)
    rows: list[str] = []
    for raw in cleaned.splitlines():
        line = " ".join(raw.split())
        if not line:
            continue
        line = _BULLET.sub("", line).strip()
        if line:
            rows.append(line)
    return rows


def _cap(text: str, limit: int) -> str:
    value = " ".join(text.split())
    if len(value) <= limit:
        return value
    return value[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def _safe(text: str) -> str:
    cleaned = redact_reply(text)
    ok, value = validate_reply(cleaned)
    return value if ok else FALLBACK


def _preview(text: str, age_mode: AgeMode) -> str:
    rows = _lines(text)
    if not rows:
        return FALLBACK
    limit = 2 if age_mode == "sprout" else 4
    preview = " ".join(rows[:limit])
    if len(rows) > limit:
        preview = preview.rstrip() + " …"
    return _cap(preview, 520)


def _terms(text: str) -> set[str]:
    return {
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if len(word) >= 3 and word not in _STOPWORDS
    }


def _definition(text: str, terms: set[str]) -> str | None:
    for term in terms:
        match = re.search(
            rf"\b{re.escape(term)}\s*:\s*(.+?)"
            rf"(?=\s+[A-Z][a-z]+\s*:|$)",
            text,
            re.IGNORECASE,
        )
        if match:
            value = re.sub(
                r"\bSession specific vocab\b.*$",
                "",
                match.group(1),
                flags=re.IGNORECASE,
            ).strip(" .")
            if len(value) >= 8:
                label = term[:1].upper() + term[1:]
                return f"{label}: {value}."
    return None


def _first_sentence(text: str) -> str:
    value = " ".join(text.split())
    parts = re.split(r"(?<=[.!?])\s+", value, maxsplit=1)
    return _cap(parts[0] if parts else value, 240)


def _best_answer(
    result: object,
    message: str,
    age_mode: AgeMode,
    *,
    limit: int | None = None,
) -> str:
    claims = getattr(result, "claims", ())
    terms = _terms(message)
    scored: list[tuple[int, int, object]] = []
    for index, claim in enumerate(claims):
        text = str(getattr(claim, "text", ""))
        words = set(re.findall(r"[a-z0-9]+", text.lower()))
        score = len(terms & words)
        for term in terms:
            if re.search(rf"\b{re.escape(term)}\s*:", text, re.IGNORECASE):
                score += 5
        scored.append((score, index, claim))
    scored.sort(key=lambda item: (-item[0], item[1]))
    if limit is None:
        limit = 2 if age_mode == "sprout" else 3
    definitions: list[str] = []
    fallback: list[str] = []
    for _score, _index, claim in scored[:limit]:
        text = str(getattr(claim, "text", ""))
        found = _definition(text, terms)
        if found:
            definitions.append(found)
        else:
            fallback.append(_first_sentence(text))
    rows = definitions or fallback
    if not rows:
        rows = _lines(str(getattr(result, "child_text", "")))
    return " ".join(rows)


def _candidate_label(label: str) -> str:
    value = " ".join(label.split())
    if len(value) <= 90:
        return value
    return value[:87].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def _route(
    payload: AskRequest, principal: Principal
) -> RoutedRequest | None:
    """Route and build child-scoped context; never break the ask screen."""
    try:
        return route_request(
            message=payload.message,
            member=principal.member,
            team_id=principal.team.id,
            session_number=payload.session_number,
        )
    except Exception:  # noqa: BLE001 - a routed miss beats a broken screen
        return None


def _resolved_session(
    payload: AskRequest, routed: RoutedRequest | None
) -> int | None:
    if payload.session_number is not None:
        return payload.session_number
    if routed is None:
        return None
    if routed.decision.session_number is not None:
        return routed.decision.session_number
    session = routed.context.session
    if session is None:
        return None
    number = session.get("number")
    return number if isinstance(number, int) else None


def _resolved_age_mode(
    payload: AskRequest, routed: RoutedRequest | None
) -> AgeMode:
    if payload.age_mode is not None:
        return payload.age_mode
    profile = routed.context.profile if routed is not None else None
    if profile is not None and profile.age_band == "5-7":
        return "sprout"
    return "builder"


def _response(
    text: str,
    *,
    status: AskStatus,
    suggestions: tuple[str, ...],
    safety: str | None = None,
    full_text: str | None = None,
    intent: str | None = None,
) -> dict[str, object]:
    reply = _safe(text)
    full_reply = _safe(_cap(full_text or text, 1200))
    if reply == FALLBACK and status != "refused":
        status = "refused"
    return {
        "reply": reply,
        "full_reply": full_reply,
        "status": status,
        "suggestions": list(suggestions),
        "safety": safety,
        "intent": intent,
    }


@router.post("/ask")
def ask(
    payload: AskRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    store: Annotated[ProjectStore, Depends(get_project_store)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    check_rate(principal)
    run = runtime.begin(
        principal=principal,
        harness_id="ask",
        phase="answer",
        route="/api/voice/ask",
        method="POST",
        input_text=payload.message,
        conversation_id=payload.conversation_id,
        age_mode=payload.age_mode,
        modality="text",
    )
    body, detail = _compose(payload, principal, store)
    harness_id = detail.pop("harness_id", None)
    phase = detail.pop("phase", None)
    if isinstance(harness_id, str) and isinstance(phase, str):
        run.set_harness(harness_id, phase)
    return run.finish(
        body,
        response,
        **detail,
    )


def _compose(
    payload: AskRequest,
    principal: Principal,
    store: ProjectStore,
) -> tuple[dict[str, object], dict[str, Any]]:
    decision = screen_message(payload.message, audience="student")
    if not decision.allowed:
        body = _response(
            decision.reply or FALLBACK,
            status="refused",
            suggestions=TAP_QUESTIONS,
            safety=decision.category,
        )
        return body, {
            "status": "refused",
            "generation_mode": "deterministic",
            "output_text": str(body["reply"]),
            "safety_category": decision.category,
            "fallback_used": False,
            "fallback_reason": "refusal",
            "evidence": {},
            "citations": [],
        }

    routed = _route(payload, principal)
    intent = routed.decision.intent if routed is not None else None
    intent_source = (
        "rule"
        if routed is not None
        else ("default" if payload.session_number is None else None)
    )
    age_mode = _resolved_age_mode(payload, routed)
    session_number = _resolved_session(payload, routed)

    if (
        routed is not None
        and routed.decision.intent == "project_recall"
        and principal.member is not None
    ):
        matches = store.recall(
            payload.message, session=session_number, limit=1
        )
        if matches:
            record, score = matches[0]
            body = _response(
                project_summary(record, age_mode),
                status="answered",
                suggestions=TAP_QUESTIONS,
                intent=intent,
            )
            return body, {
                "harness_id": "project-recall",
                "status": "answered",
                "generation_mode": "deterministic",
                "output_text": str(body["reply"]),
                "intent": intent,
                "intent_source": intent_source,
                "evidence": {
                    "project_id": getattr(record, "id", None),
                    "project_updated_at": getattr(
                        record, "updated_at", None
                    ),
                    "score": round(float(score), 4),
                },
                "citations": [],
            }

    try:
        result = answer_question(
            payload.message,
            audience="child",
            session_number=session_number,
        )
    except Exception:  # noqa: BLE001 - a grounded refusal beats a broken screen
        body = _response(
            FALLBACK,
            status="refused",
            suggestions=TAP_QUESTIONS,
            intent=intent,
        )
        return body, {
            "status": "refused",
            "generation_mode": "deterministic",
            "output_text": str(body["reply"]),
            "intent": intent,
            "intent_source": intent_source,
            "fallback_used": None,
            "evidence": {"session_number": session_number},
            "citations": [],
        }

    evidence: dict[str, object] = {
        "session_number": session_number,
        "confidence": round(float(result.confidence), 4),
        "candidate_count": len(result.candidates),
        "nearest_unit_ids": [
            unit.label for unit in result.nearest_units
        ][:10],
        "claim_citation_ids": [
            citation
            for claim in result.claims
            for citation in claim.citations
        ][:20],
    }

    if result.status == "answered":
        best = _best_answer(result, payload.message, age_mode)
        full = _best_answer(
            result,
            payload.message,
            age_mode,
            limit=6,
        )
        body = _response(
            _cap(best, 520) or _preview(full, age_mode),
            full_text=full or best,
            status="answered",
            suggestions=TAP_QUESTIONS,
            intent=intent,
        )
        return body, {
            "status": "answered",
            "generation_mode": "deterministic",
            "output_text": str(body["reply"]),
            "intent": intent,
            "intent_source": intent_source,
            "confidence": round(float(result.confidence), 4),
            "candidate_count": len(result.candidates),
            "evidence": evidence,
            "citations": [
                citation
                for claim in result.claims
                for citation in claim.citations
            ],
        }

    if result.status == "candidates" and result.candidates:
        choices = tuple(
            _candidate_label(candidate.label)
            for candidate in result.candidates[:3]
        )
        body = _response(
            CANDIDATE_PROMPT,
            status="candidates",
            suggestions=choices,
            intent=intent,
        )
        return body, {
            "status": "candidates",
            "generation_mode": "deterministic",
            "output_text": str(body["reply"]),
            "intent": intent,
            "intent_source": intent_source,
            "confidence": round(float(result.confidence), 4),
            "candidate_count": len(result.candidates),
            "evidence": evidence,
            "citations": [],
        }

    body = _response(
        FALLBACK,
        status="refused",
        suggestions=TAP_QUESTIONS,
        intent=intent,
    )
    return body, {
        "status": "refused",
        "generation_mode": "deterministic",
        "output_text": str(body["reply"]),
        "intent": intent,
        "intent_source": intent_source,
        "confidence": round(float(result.confidence), 4),
        "candidate_count": len(result.candidates),
        "evidence": evidence,
        "citations": [],
    }
