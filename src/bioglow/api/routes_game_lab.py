"""Free-style Game Lab retrieval and the multi-component game planner."""

from __future__ import annotations

from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from bioglow.api.auth import Principal
from bioglow.api.deps import require_kid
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
) -> dict[str, object]:
    age_band = _age_band(principal)
    child = LearnerProfile(kind="child", age_band=age_band)
    candidates = rank_grounded_games(
        payload.text,
        inventory_from_availability(),
        child,
        limit=5,
    )
    return {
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


@router.post("/plan")
def plan(
    payload: GamePlanRequest,
    principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    age_band = _age_band(principal)
    child = LearnerProfile(kind="child", age_band=age_band)
    answers = dict(payload.answers)
    if payload.strategy is not None:
        answers["strategy"] = payload.strategy
    game_plan = build_game_plan(
        payload.text,
        inventory=inventory_from_availability(),
        child=child,
        age_band=age_band,
        answers=answers,
        strategy=payload.strategy or "core",
        selected_builds=payload.selected_builds,
        include_household=payload.include_household,
        approved=payload.approved,
    )
    next_question: PlanQuestion | None = game_plan.next_question
    return {
        "plan": asdict(game_plan),
        "reply": plan_reply(game_plan),
        "next_question": (
            asdict(next_question) if next_question is not None else None
        ),
    }


@router.post("/intent")
def intent(
    payload: GameIdeaRequest,
    principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    """Expose the parse-and-query step for the facilitator view."""
    age_band = _age_band(principal)
    parsed = parse_game_request(
        payload.text,
        inventory=inventory_from_availability(),
        age_band=age_band,
    )
    return asdict(parsed)
