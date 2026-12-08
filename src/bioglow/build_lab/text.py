"""Optional text-generation helpers: wording only, off by default."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Protocol

from bioglow.build_lab.types import (
    ChildView,
    SpokenString,
    TextField,
    TextOverlay,
    TextPolicy,
    TextRequest,
    TextResult,
)

BANNED = ("coach-only", "needs_review", "rights: pending", "Swap:", "Maker idea:", "Your idea:")


class TextAdapter(Protocol):
    def adapt(self, request: TextRequest) -> TextResult: ...


class NullTextAdapter:
    def adapt(self, request: TextRequest) -> TextResult:
        raise RuntimeError("text generation is disabled")


def _spoken(text: str) -> SpokenString:
    return SpokenString(text=text, speech=text)


def collect_text_fields(
    view: ChildView, policy: TextPolicy
) -> TextRequest | None:
    if not policy.enabled:
        return None
    fields: list[TextField] = [
        TextField(
            field_id="title",
            kind="title",
            authored_text=view.summary.title.text,
            authored_speech=view.summary.title.speech,
            max_words=None,
            claims=(),
            allowed_facts=(),
            context=view.summary.purpose,
        ),
        TextField(
            field_id="summary",
            kind="summary",
            authored_text=view.summary.summary.text,
            authored_speech=view.summary.summary.speech,
            max_words=14,
            claims=(),
            allowed_facts=(),
            context=view.summary.title.text,
        ),
    ]
    for requirement in view.requirements:
        fields.append(
            TextField(
                field_id=f"req:{requirement.requirement_id}:label",
                kind="choice",
                authored_text=requirement.label.text,
                authored_speech=requirement.label.speech,
                max_words=8,
                claims=(),
                allowed_facts=(),
                context=view.summary.title.text,
            )
        )
    if not fields:
        return None
    return TextRequest(
        plan_id=view.summary.plan_id,
        plan_version=view.summary.plan_version,
        age_band=view.summary.age_band,
        policy=policy,
        fields=tuple(fields),
    )


def _authored_fields(view: ChildView) -> dict[str, str]:
    fields = {
        "title": view.summary.title.text,
        "summary": view.summary.summary.text,
    }
    for requirement in view.requirements:
        fields[f"req:{requirement.requirement_id}:label"] = requirement.label.text
    return fields


def _reject(overlay: Mapping[str, TextOverlay], view: ChildView) -> bool:
    authored = _authored_fields(view)
    if not overlay:
        return True
    for field_id, value in overlay.items():
        if field_id not in authored:
            return True
        if not value.text.strip():
            return True
        if any(token.lower() in value.text.lower() for token in BANNED):
            return True
    return False


def apply_text_overlay(view: ChildView, result: TextResult) -> ChildView:
    if result.status != "ok" or _reject(result.overlay, view):
        return view
    summary = replace(
        view.summary,
        title=(
            _spoken(result.overlay["title"].text)
            if "title" in result.overlay
            else view.summary.title
        ),
        summary=(
            _spoken(result.overlay["summary"].text)
            if "summary" in result.overlay
            else view.summary.summary
        ),
    )
    requirements = tuple(
        replace(
            requirement,
            label=(
                _spoken(result.overlay[f"req:{requirement.requirement_id}:label"].text)
                if f"req:{requirement.requirement_id}:label" in result.overlay
                else requirement.label
            ),
        )
        for requirement in view.requirements
    )
    return replace(view, summary=summary, requirements=requirements)
