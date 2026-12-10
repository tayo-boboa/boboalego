"""T-041 Build Lab engine.

A pure, deterministic composer for one bounded activity plan. See
`docs/design/t041-build-lab-surface.md` and the T-041 design documents.
"""

from bioglow.build_lab.adapt import (
    AdaptationProvider,
    GameAdaptation,
    NullAdaptationProvider,
    StepWording,
    adapt_blueprint,
    validate_adaptation,
)
from bioglow.build_lab.blueprint import (
    BlueprintPart,
    BlueprintStep,
    GameBlueprint,
    blueprint_draft,
    compose_blueprint,
    validate_blueprint,
)
from bioglow.build_lab.compose import compose_plan
from bioglow.build_lab.save import build_save_payload
from bioglow.build_lab.segments import (
    GroundedGame,
    SegmentMatch,
    find_segment,
    ground_game,
    rank_grounded_games,
    rank_segments,
)
from bioglow.build_lab.session import apply_action, start_session
from bioglow.build_lab.text import (
    NullTextAdapter,
    TextAdapter,
    apply_text_overlay,
    collect_text_fields,
)
from bioglow.build_lab.types import (
    BuildDraft,
    BuildLabAction,
    BuildLabError,
    BuildLabRequest,
    BuildLabSession,
    BuildPlan,
    ChildView,
    CoachView,
    ContentRef,
    Explanation,
    InventorySnapshot,
    LearnerProfile,
    SavePayload,
    TextPolicy,
)
from bioglow.build_lab.view import explain, render_child, render_coach

__all__ = [
    "AdaptationProvider",
    "BlueprintPart",
    "BlueprintStep",
    "BuildDraft",
    "BuildLabAction",
    "BuildLabError",
    "BuildLabRequest",
    "BuildLabSession",
    "BuildPlan",
    "ChildView",
    "CoachView",
    "ContentRef",
    "Explanation",
    "GameAdaptation",
    "GameBlueprint",
    "GroundedGame",
    "InventorySnapshot",
    "LearnerProfile",
    "NullAdaptationProvider",
    "NullTextAdapter",
    "SavePayload",
    "SegmentMatch",
    "StepWording",
    "TextAdapter",
    "TextPolicy",
    "adapt_blueprint",
    "apply_action",
    "apply_text_overlay",
    "blueprint_draft",
    "build_save_payload",
    "collect_text_fields",
    "compose_blueprint",
    "compose_plan",
    "explain",
    "find_segment",
    "ground_game",
    "rank_grounded_games",
    "rank_segments",
    "render_child",
    "render_coach",
    "start_session",
    "validate_adaptation",
    "validate_blueprint",
]
