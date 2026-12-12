"""Free-style Game Lab retrieval and the multi-component game planner."""

from __future__ import annotations

from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field, field_validator

from bioglow.api.auth import Principal
from bioglow.api.deps import get_assistance_runtime, require_kid
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.build_lab import (
    LearnerProfile,
    PlanQuestion,
    build_game_plan,
    parse_game_request,
    plan_reply,
    rank_grounded_games,
)
from bioglow.build_lab.content import inventory_from_availability
from bioglow.build_lab.types import AgeBand

router = APIRouter(prefix="/api/game-lab", tags=["game-lab"])

GameStrategy = Literal["core", "split", "simple", "bigger"]


class GameIdeaRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    conversation_id: str | None = Field(default=None, max_length=64)

    @field_validator("text")
    @classmethod
    def _text_not_blank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("Describe the game first.")
        return text


class GamePlanRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    answers: dict[str, str] = Field(default_factory=dict)
    strategy: GameStrategy | None = None
    selected_builds: dict[str, str] = Field(default_factory=dict)
    include_household: bool = True
    approved: bool = False
    conversation_id: str | None = Field(default=None, max_length=64)

    @field_validator("text")
    @classmethod
    def _text_not_blank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("Describe the game first.")
        return text


def _age_band(principal: Principal) -> AgeBand:
    return "sprout" if principal.age_band == "5-7" else "builder"


@router.post("/describe")
def describe(
    payload: GameIdeaRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    age_band = _age_band(principal)
    run = runtime.begin(
        principal=principal,
        harness_id="game-lab",
        phase="describe",
        route="/api/game-lab/describe",
        method="POST",
        input_text=payload.text,
        conversation_id=payload.conversation_id,
        audience="child",
        age_mode=age_band,
    )
    child = LearnerProfile(kind="child", age_band=age_band)
    candidates = rank_grounded_games(
        payload.text,
        inventory_from_availability(),
        child,
        limit=5,
    )
    body: dict[str, object] = {
        "text": payload.text,
        "candidates": [
            {
                "candidate_id": game.segment.blueprint.blueprint_id,
                "build_id": game.segment.build_id,
                "title": game.segment.build_title,
                "pages": list(game.segment.pages),
                "matched_capabilities": list(
                    game.segment.matched_capabilities
                ),
                "matched_families": list(game.segment.matched_families),
                "steps": len(game.segment.blueprint.steps),
                "parts": [
                    {
                        "part_id": part.part_id,
                        "name": part.name,
                        "quantity": part.quantity,
                        "color": part.color,
                    }
                    for part in game.segment.blueprint.parts
                ],
            }
            for game in candidates
        ],
    }
    return run.finish(
        body,
        response,
        status="candidates" if candidates else "refused",
        generation_mode="deterministic",
        output_text=str(body["text"]),
        candidate_count=len(candidates),
        evidence={
            "candidate_build_ids": [
                game.segment.build_id for game in candidates
            ],
            "component_ids": [
                blueprint_id
                for game in candidates
                for blueprint_id in [game.segment.blueprint.blueprint_id]
            ],
        },
    )


@router.post("/plan")
def plan(
    payload: GamePlanRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    age_band = _age_band(principal)
    run = runtime.begin(
        principal=principal,
        harness_id="game-lab",
        phase="plan",
        route="/api/game-lab/plan",
        method="POST",
        input_text=payload.text,
        conversation_id=payload.conversation_id,
        audience="child",
        age_mode=age_band,
    )
    child = LearnerProfile(kind="child", age_band=age_band)
    answers = dict(payload.answers)
    strategy = payload.strategy or "core"
    if payload.strategy is not None:
        answers["strategy"] = payload.strategy
    game_plan = build_game_plan(
        payload.text,
        inventory=inventory_from_availability(),
        child=child,
        age_band=age_band,
        answers=answers,
        strategy=strategy,
        selected_builds=payload.selected_builds,
        include_household=payload.include_household,
        approved=payload.approved,
    )
    next_question: PlanQuestion | None = game_plan.next_question
    body: dict[str, object] = {
        "plan": asdict(game_plan),
        "reply": plan_reply(game_plan),
        "next_question": (
            asdict(next_question) if next_question is not None else None
        ),
    }
    component_ids = [
        component.build_id
        for component in getattr(game_plan, "components", ())
    ]
    return run.finish(
        body,
        response,
        status="answered",
        generation_mode="deterministic",
        output_text=str(body["reply"]),
        plan_id=getattr(game_plan, "plan_id", None),
        plan_version=getattr(game_plan, "version", None),
        evidence={
            "component_ids": component_ids,
            "next_question_id": (
                next_question.kind if next_question is not None else None
            ),
            "strategy": strategy,
            "include_household": payload.include_household,
        },
    )


@router.post("/intent")
def intent(
    payload: GameIdeaRequest,
    principal: Annotated[Principal, Depends(require_kid)],
    response: Response,
    runtime: Annotated[
        AssistanceRuntime, Depends(get_assistance_runtime)
    ],
) -> dict[str, object]:
    """Expose the parse-and-query step for the facilitator view."""
    age_band = _age_band(principal)
    run = runtime.begin(
        principal=principal,
        harness_id="game-lab",
        phase="intent",
        route="/api/game-lab/intent",
        method="POST",
        input_text=payload.text,
        conversation_id=payload.conversation_id,
        audience="child",
        age_mode=age_band,
    )
    parsed = parse_game_request(
        payload.text,
        inventory=inventory_from_availability(),
        age_band=age_band,
    )
    body = asdict(parsed)
    queries = body.get("queries", [])
    return run.finish(
        body,
        response,
        status="answered",
        generation_mode="deterministic",
        output_text=str(body.get("strategy", "")),
        evidence={
            "strategy": body.get("strategy"),
            "include_household": body.get("include_household"),
            "query_count": len(queries) if isinstance(queries, list) else None,
        },
    )
