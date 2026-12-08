"""Kit role coverage for pattern composition.

A kit is a read-only view over a source build. The scorer answers one question:
which build roles can this kit provide for a given pattern? Missing roles are
filled by content-pack primitives or a coach step.
"""

from __future__ import annotations

from dataclasses import dataclass

PATTERN_ROLES: dict[str, tuple[str, ...]] = {
    "path_maze": (
        "base_surface",
        "path_wall",
        "start_marker",
        "goal_marker",
        "token",
    ),
    "target_aim": ("launcher", "target", "token", "backstop"),
    "relay_race": ("track", "token", "start_finish", "obstacle"),
    "balance_tower": ("base", "tower", "counterweight", "test_platform"),
    "story_roleplay": ("scene_base", "characters", "props", "sign"),
}

KIT_ROLES: dict[str, frozenset[str]] = {
    "a-maze-ing": frozenset(
        {
            "base_surface",
            "path_wall",
            "start_marker",
            "goal_marker",
            "token",
            "target",
            "backstop",
        }
    ),
    "levers": frozenset({"launcher", "pivot", "base", "load", "token"}),
    "weightlifter": frozenset(
        {"launcher", "base", "load", "counterweight", "token", "tower"}
    ),
    "merry-go-round": frozenset({"track", "base", "spinner", "token"}),
    "content-pack": frozenset(
        {
            "base_surface",
            "path_wall",
            "start_marker",
            "goal_marker",
            "token",
            "launcher",
            "target",
            "backstop",
            "base",
            "tower",
            "counterweight",
            "test_platform",
            "scene_base",
            "characters",
            "props",
            "sign",
        }
    ),
}


@dataclass(frozen=True)
class KitScore:
    kit_id: str
    pattern_id: str
    provided: tuple[str, ...]
    missing: tuple[str, ...]
    coverage: float


def score_kit(kit_id: str, pattern_id: str) -> KitScore:
    required = PATTERN_ROLES.get(pattern_id)
    if required is None:
        raise KeyError(pattern_id)
    provided_roles = KIT_ROLES.get(kit_id)
    if provided_roles is None:
        raise KeyError(kit_id)
    provided = tuple(role for role in required if role in provided_roles)
    missing = tuple(role for role in required if role not in provided_roles)
    return KitScore(
        kit_id=kit_id,
        pattern_id=pattern_id,
        provided=provided,
        missing=missing,
        coverage=len(provided) / len(required),
    )


THEME_KIT_AFFINITY: dict[str, str] = {
    "crane": "levers",
    "penalty": "a-maze-ing",
    "rainforest_rescue": "a-maze-ing",
    "treehouse": "content-pack",
    "team_model_story": "content-pack",
    "spin_round": "merry-go-round",
    "rescue_lift": "weightlifter",
}


def select_kit(
    pattern_id: str, theme_id: str, explicit: str | None = None
) -> str:
    if explicit:
        return explicit
    if theme_id in THEME_KIT_AFFINITY:
        return THEME_KIT_AFFINITY[theme_id]
    ranked = rank_kits(
        pattern_id,
        tuple(kit for kit in KIT_ROLES if kit != "content-pack"),
    )
    return ranked[0].kit_id if ranked else "content-pack"


def rank_kits(pattern_id: str, kit_ids: tuple[str, ...]) -> tuple[KitScore, ...]:
    scores = [score_kit(kit_id, pattern_id) for kit_id in kit_ids]
    return tuple(
        sorted(
            scores,
            key=lambda item: (-item.coverage, len(item.missing), item.kit_id),
        )
    )
