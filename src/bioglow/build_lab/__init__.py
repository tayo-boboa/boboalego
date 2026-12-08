"""T-041 Build Lab engine.

A pure, deterministic composer for one bounded activity plan. See
`docs/design/t041-build-lab-surface.md` and the T-041 design documents.
"""

from bioglow.build_lab.compose import compose_plan
from bioglow.build_lab.save import build_save_payload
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
    "InventorySnapshot",
    "LearnerProfile",
    "NullTextAdapter",
    "SavePayload",
    "TextAdapter",
    "TextPolicy",
    "apply_action",
    "apply_text_overlay",
    "build_save_payload",
    "collect_text_fields",
    "compose_plan",
    "explain",
    "render_child",
    "render_coach",
    "start_session",
]
