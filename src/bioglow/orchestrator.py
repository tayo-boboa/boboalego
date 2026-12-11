"""Rule-first intent routing and child-scoped request assembly.

Spec 0003 §2 puts the intent router before the context builder. The rules here
are deterministic and cover the golden set. A model is consulted only when the
rules are ambiguous or silent; when no model is configured, an unknown request
falls back to ``question``.

The router never widens the context. ``route_request`` passes the active
member and team to :func:`bioglow.context.build_context`, which drops every
item that is not owned by that member.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, Protocol

import httpx

from bioglow.assistant_generator import (
    GEMINI_DEFAULT_MODEL,
    GROQ_DEFAULT_MODEL,
    OPENROUTER_DEFAULT_MODEL,
)
from bioglow.build_lab.types import InventorySnapshot
from bioglow.config import Settings
from bioglow.context import MAX_CONTEXT_TOKENS, ContextBundle, build_context
from bioglow.retrieval import Index, RetrievalHit

if TYPE_CHECKING:
    from bioglow.api.auth import Member

Intent = Literal[
    "session_plan",
    "question",
    "idea",
    "game_co_creation",
    "project_recall",
]
IntentSource = Literal["rule", "model", "default"]

INTENTS: tuple[Intent, ...] = (
    "session_plan",
    "question",
    "idea",
    "game_co_creation",
    "project_recall",
)

# Most specific first. Used only to break a score tie when no model is
# available, so a general interrogative never wins over a concrete request.
_TIE_BREAK: tuple[Intent, ...] = (
    "project_recall",
    "session_plan",
    "game_co_creation",
    "idea",
    "question",
)

# (intent, weight, pattern). Strong phrases carry more weight than a single
# keyword, which keeps "what should we build today" an idea rather than a
# generic question or a session plan.
_RULES: tuple[tuple[Intent, int, str], ...] = (
    (
        "project_recall",
        3,
        r"\bwhat did we (?:build|make|do)\b",
    ),
    ("project_recall", 3, r"\blast (?:time|session|week)\b"),
    ("project_recall", 3, r"\bour (?:project|build|model|game)\b"),
    ("project_recall", 3, r"\btell me about our\b"),
    ("project_recall", 3, r"\bremember (?:when|what|our)\b"),
    ("project_recall", 2, r"\bprevious (?:session|project|build)\b"),
    ("project_recall", 2, r"\bwhat have we (?:built|made|done)\b"),
    ("session_plan", 3, r"\bwhat do we do\b"),
    ("session_plan", 3, r"\bwhat are we doing\b"),
    ("session_plan", 3, r"\bwhat'?s the plan\b"),
    ("session_plan", 2, r"\bplan\b"),
    ("session_plan", 2, r"\bagenda\b"),
    ("session_plan", 2, r"\bschedule\b"),
    ("session_plan", 2, r"\btoday\b"),
    ("session_plan", 1, r"\bsession\s*\d{1,2}\b"),
    ("session_plan", 2, r"\b\d{1,3}\s*minutes\b"),
    ("session_plan", 2, r"\bhow long\b"),
    ("game_co_creation", 3, r"\bmake it mine\b"),
    ("game_co_creation", 3, r"\bhow do we play\b"),
    ("game_co_creation", 3, r"\bco[- ]?create\b"),
    ("game_co_creation", 2, r"\bgame\b"),
    ("game_co_creation", 2, r"\brules?\b"),
    ("game_co_creation", 2, r"\bplay\b"),
    ("idea", 3, r"\bwhat (?:can|should|could) we (?:build|make|invent)\b"),
    ("idea", 3, r"\bidea\b"),
    ("idea", 2, r"\binvent\b"),
    ("idea", 2, r"\bdesign\b"),
    ("idea", 2, r"\bcreate\b"),
    ("idea", 1, r"\bproject\b"),
    ("idea", 1, r"\bbuild\b"),
    ("idea", 1, r"\bmake\b"),
    ("question", 1, r"\bwhat\b"),
    ("question", 1, r"\bwhy\b"),
    ("question", 1, r"\bhow\b"),
    ("question", 1, r"\bwhere\b"),
    ("question", 1, r"\bwhen\b"),
    ("question", 1, r"\bwho\b"),
    ("question", 1, r"\bwhich\b"),
    ("question", 1, r"\bcan\b"),
    ("question", 1, r"\b(?:is|are|does|do)\b"),
)

_SESSION_PATTERN = re.compile(r"\bsession\s*(\d{1,2})\b", re.IGNORECASE)
_MAX_CLASSIFIER_MESSAGE = 600


@dataclass(frozen=True)
class IntentDecision:
    """The routed intent plus the evidence that produced it."""

    intent: Intent
    source: IntentSource
    confidence: float
    matched: tuple[str, ...]
    session_number: int | None
    ambiguous: bool


@dataclass(frozen=True)
class RoutedRequest:
    """An intent decision and the child-scoped context for that request."""

    message: str
    decision: IntentDecision
    context: ContextBundle


class IntentModel(Protocol):
    """Optional model fallback used only when the rules are ambiguous."""

    def classify(
        self, message: str, intents: Sequence[Intent]
    ) -> str | None: ...


def _session_number(text: str) -> int | None:
    for match in _SESSION_PATTERN.finditer(text):
        value = int(match.group(1))
        if 1 <= value <= 10:
            return value
    return None


def _rule_scores(
    text: str,
) -> tuple[dict[Intent, int], dict[Intent, list[str]]]:
    scores: dict[Intent, int] = {intent: 0 for intent in INTENTS}
    matched: dict[Intent, list[str]] = {intent: [] for intent in INTENTS}
    for intent, weight, pattern in _RULES:
        if re.search(pattern, text, re.IGNORECASE):
            scores[intent] += weight
            matched[intent].append(pattern)
    return scores, matched


def _ranked(scores: Mapping[Intent, int]) -> list[Intent]:
    return sorted(
        INTENTS,
        key=lambda intent: (
            -scores[intent],
            _TIE_BREAK.index(intent),
        ),
    )


def classify_intent(
    message: str,
    *,
    model: IntentModel | None = None,
) -> IntentDecision:
    """Classify one request, consulting the model only when rules are unclear.

    A blank or unrecognised message is not guessed at: it becomes a
    ``question`` with ``source="default"``. If a model is supplied, it may
    resolve an unknown or tied message before that default applies.
    """
    text = " ".join(message.split())
    session_number = _session_number(text)
    if not text:
        return IntentDecision(
            intent="question",
            source="default",
            confidence=0.0,
            matched=(),
            session_number=None,
            ambiguous=True,
        )

    scores, matched = _rule_scores(text)
    ranked = _ranked(scores)
    top = ranked[0]
    top_score = scores[top]
    second_score = scores[ranked[1]]
    ambiguous = top_score == 0 or top_score == second_score

    if ambiguous and model is not None:
        candidate = model.classify(text, INTENTS)
        if candidate in INTENTS:
            return IntentDecision(
                intent=candidate,
                source="model",
                confidence=0.6,
                matched=(),
                session_number=session_number,
                ambiguous=True,
            )

    if top_score == 0:
        return IntentDecision(
            intent="question",
            source="default",
            confidence=0.0,
            matched=(),
            session_number=session_number,
            ambiguous=True,
        )

    confidence = 0.9 if top_score > second_score else 0.5
    return IntentDecision(
        intent=top,
        source="rule",
        confidence=confidence,
        matched=tuple(matched[top]),
        session_number=session_number,
        ambiguous=ambiguous,
    )


def route_request(
    *,
    message: str,
    member: Member | None,
    team_id: str,
    session_number: int | None = None,
    inventory: InventorySnapshot | None = None,
    open_items: Sequence[Mapping[str, Any]] = (),
    recent_projects: Sequence[Mapping[str, Any]] = (),
    retrieval_hits: Sequence[RetrievalHit] = (),
    index: Index | None = None,
    max_tokens: int = MAX_CONTEXT_TOKENS,
    model: IntentModel | None = None,
) -> RoutedRequest:
    """Route a request and build its child-scoped context."""
    decision = classify_intent(message, model=model)
    context = build_context(
        message=message,
        intent=decision.intent,
        member=member,
        team_id=team_id,
        session_number=session_number or decision.session_number,
        inventory=inventory,
        open_items=open_items,
        recent_projects=recent_projects,
        retrieval_hits=retrieval_hits,
        index=index,
        max_tokens=max_tokens,
    )
    return RoutedRequest(message=message, decision=decision, context=context)


@dataclass(frozen=True)
class _Provider:
    name: str
    url: str
    api_key: str
    model: str
    gemini: bool = False


def _classifier_prompt(message: str, intents: Sequence[Intent]) -> str:
    labels = ", ".join(intents)
    text = " ".join(message.split())[:_MAX_CLASSIFIER_MESSAGE]
    return (
        "Classify the child's request for a LEGO club assistant. "
        f"Choose exactly one intent from: {labels}. "
        'Return JSON only, for example {"intent": "question"}.\n'
        f"Request: {text}"
    )


def _intent_from_text(text: str, intents: Sequence[Intent]) -> str | None:
    value = text.strip()
    try:
        payload = json.loads(value)
    except json.JSONDecodeError:
        payload = None
    if isinstance(payload, dict):
        candidate = payload.get("intent")
        if isinstance(candidate, str):
            value = candidate.strip().lower()
    lowered = value.lower()
    for intent in sorted(intents, key=len, reverse=True):
        if re.search(rf"\b{re.escape(intent)}\b", lowered):
            return intent
    return None


class ModelIntentClassifier:
    """OpenAI-compatible and Gemini classifier with provider fallback.

    Providers are tried in order. Any provider failure is swallowed so the
    caller can keep the deterministic rule result.
    """

    def __init__(
        self,
        providers: Sequence[_Provider],
        *,
        timeout: float = 4.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.providers = tuple(providers)
        self.timeout = timeout
        self._transport = transport

    def classify(
        self, message: str, intents: Sequence[Intent]
    ) -> str | None:
        for provider in self.providers:
            try:
                return self._classify_with(provider, message, intents)
            except (
                httpx.HTTPError,
                json.JSONDecodeError,
                KeyError,
                IndexError,
                TypeError,
                ValueError,
            ):
                continue
        return None

    def _classify_with(
        self,
        provider: _Provider,
        message: str,
        intents: Sequence[Intent],
    ) -> str | None:
        prompt = _classifier_prompt(message, intents)
        with httpx.Client(
            timeout=self.timeout, transport=self._transport
        ) as client:
            if provider.gemini:
                response = client.post(
                    provider.url,
                    params={"key": provider.api_key},
                    json={
                        "contents": [
                            {"role": "user", "parts": [{"text": prompt}]}
                        ],
                        "generationConfig": {
                            "temperature": 0.0,
                            "maxOutputTokens": 24,
                            "responseMimeType": "application/json",
                        },
                    },
                )
            else:
                response = client.post(
                    provider.url,
                    headers={
                        "Authorization": f"Bearer {provider.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": provider.model,
                        "temperature": 0.0,
                        "max_tokens": 24,
                        "messages": [
                            {"role": "user", "content": prompt}
                        ],
                        "response_format": {"type": "json_object"},
                    },
                )
        response.raise_for_status()
        data = response.json()
        if provider.gemini:
            text = str(
                data["candidates"][0]["content"]["parts"][0]["text"]
            )
        else:
            text = str(data["choices"][0]["message"]["content"])
        return _intent_from_text(text, intents)


def build_intent_model(
    settings: Settings | None = None,
) -> IntentModel | None:
    """Build the free-first classifier chain, or ``None`` when disabled.

    Order matches the rest of the assistant: Groq, OpenRouter free, then
    Gemini. ``BIOGLOW_ASSISTANT_PROVIDER=off`` keeps the router deterministic.
    """
    if os.environ.get("BIOGLOW_ASSISTANT_PROVIDER", "auto").lower() in {
        "off",
        "none",
        "deterministic",
        "guide",
    }:
        return None
    settings = settings or Settings.from_env()
    providers: list[_Provider] = []
    if settings.groq_api_key:
        providers.append(
            _Provider(
                name="groq",
                url="https://api.groq.com/openai/v1/chat/completions",
                api_key=settings.groq_api_key,
                model=os.environ.get(
                    "BIOGLOW_GROQ_MODEL", GROQ_DEFAULT_MODEL
                ),
            )
        )
    if settings.openrouter_api_key:
        providers.append(
            _Provider(
                name="openrouter",
                url="https://openrouter.ai/api/v1/chat/completions",
                api_key=settings.openrouter_api_key,
                model=os.environ.get(
                    "BIOGLOW_OPENROUTER_MODEL", OPENROUTER_DEFAULT_MODEL
                ),
            )
        )
    if settings.gemini_api_key:
        providers.append(
            _Provider(
                name="gemini",
                url=(
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{GEMINI_DEFAULT_MODEL}:generateContent"
                ),
                api_key=settings.gemini_api_key,
                model=GEMINI_DEFAULT_MODEL,
                gemini=True,
            )
        )
    if not providers:
        return None
    return ModelIntentClassifier(providers)
