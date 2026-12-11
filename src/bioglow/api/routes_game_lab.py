"""Free-style Game Lab retrieval using the deterministic Build Lab engine."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from bioglow.api.auth import Principal
from bioglow.api.deps import require_kid
from bioglow.build_lab import LearnerProfile, rank_grounded_games
from bioglow.build_lab.content import inventory_from_availability
from bioglow.build_lab.types import AgeBand

router = APIRouter(prefix="/api/game-lab", tags=["game-lab"])


class GameIdeaRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@router.post("/describe")
def describe(
    payload: GameIdeaRequest,
    principal: Annotated[Principal, Depends(require_kid)],
) -> dict[str, object]:
    age_band: AgeBand = (
        "sprout" if principal.age_band == "5-7" else "builder"
    )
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
                "matched_capabilities": list(game.segment.matched_capabilities),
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
