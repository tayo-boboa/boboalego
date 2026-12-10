"""Validated game blueprints built from reviewed content.

A blueprint is a plain, serializable description of one game: the parts a child
needs, the steps to assemble them, and a test. Build logic produces it from an
authored composition, a build-guide segment, or a reviewed family rule. The
engine validates the data against the reviewed catalog, resolves materials with
the same resolver, and renders the plan.

An optional reasoning agent never builds a blueprint. It receives a grounded one
and may adapt its wording only; see ``adapt.py``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from bioglow.build_lab.content import (
    Composition,
    ContentPack,
    InlinePart,
    InlineStep,
    default_content_pack,
    known_design_ids,
)
from bioglow.build_lab.recipe import compose_recipe
from bioglow.build_lab.resolver import canonical_hash
from bioglow.build_lab.types import (
    AgeBand,
    BuildDraft,
    BuildLabError,
    BuildPlan,
    EvidenceTier,
    InventorySnapshot,
    LearnerProfile,
    Provenance,
    Purpose,
)

BlueprintOrigin = Literal["authored", "build_guide"]

# A design ID is one numeric design with an optional letter suffix. A source
# label such as "3022 or 3023" names a choice, not one part, and is rejected.
DESIGN_ID = re.compile(r"^\d{4,7}(?:[a-z]\d*)?$")


@dataclass(frozen=True)
class BlueprintPart:
    part_id: str
    name: str
    quantity: int
    role: str = "part"
    color: str | None = None
    color_critical: bool = False
    confidence_band: str | None = "answer"


@dataclass(frozen=True)
class BlueprintStep:
    instruction: str
    verification: str
    requirement_roles: tuple[str, ...] = ()
    step_id: str | None = None
    provenance: tuple[Provenance, ...] = ()


@dataclass(frozen=True)
class GameBlueprint:
    blueprint_id: str
    title: str
    summary: str
    goal: str
    rules: tuple[str, ...]
    parts: tuple[BlueprintPart, ...]
    steps: tuple[BlueprintStep, ...]
    test_instruction: str
    test_verification: str
    pattern_id: str = "build_case"
    origin: BlueprintOrigin = "authored"
    session_number: int = 5
    session_title: str = "Science Helpers"
    core_values: tuple[str, ...] = ("discovery", "fun")
    source_pages: tuple[int, ...] = ()
    adapted_by: str | None = None
    test_provenance: tuple[Provenance, ...] = ()


def validate_blueprint(blueprint: GameBlueprint) -> tuple[str, ...]:
    """Return every problem that stops a blueprint from becoming a plan."""
    errors: list[str] = []
    for field in ("blueprint_id", "title", "summary", "goal", "pattern_id"):
        if not str(getattr(blueprint, field)).strip():
            errors.append(f"{field} is required")
    if not blueprint.rules:
        errors.append("at least one rule is required")
    if not blueprint.parts:
        errors.append("at least one part is required")
    if not blueprint.steps:
        errors.append("at least one step is required")
    if not blueprint.test_instruction.strip():
        errors.append("test_instruction is required")
    if not blueprint.test_verification.strip():
        errors.append("test_verification is required")

    known = known_design_ids()
    seen: set[tuple[str, str]] = set()
    roles: set[str] = set()
    for part in blueprint.parts:
        if not DESIGN_ID.match(part.part_id):
            errors.append(
                f"part {part.part_id!r} is not a single design ID"
            )
        elif part.part_id not in known:
            errors.append(
                f"part {part.part_id!r} is not in the reviewed catalog"
            )
        if part.quantity <= 0:
            errors.append(f"part {part.part_id!r} needs a positive quantity")
        if not part.name.strip():
            errors.append(f"part {part.part_id!r} needs a name")
        if part.color_critical and not part.color:
            errors.append(
                f"colour-critical part {part.part_id!r} needs a colour"
            )
        identity = (part.part_id, (part.color or "").lower())
        if identity in seen:
            errors.append(
                f"part {part.part_id!r} has a duplicate row for the same colour"
            )
        seen.add(identity)
        roles.add(part.role)

    for index, step in enumerate(blueprint.steps, start=1):
        if not step.instruction.strip():
            errors.append(f"step {index} has no instruction")
        if not step.verification.strip():
            errors.append(f"step {index} has no verification")
        for role in step.requirement_roles:
            if role not in roles:
                errors.append(
                    f"step {index} names unknown role {role!r}"
                )
    return tuple(errors)


def _part_provenance(
    pack: ContentPack, blueprint: GameBlueprint, index: int
) -> Provenance:
    return Provenance(
        klass="source_step",
        source_kind="content_pack",
        locator={
            "pack_id": pack.pack_id,
            "content_version": pack.version,
            "fragment_id": f"{blueprint.blueprint_id}-part-{index}",
            "hash": canonical_hash(
                {
                    "blueprint_id": blueprint.blueprint_id,
                    "part_index": index,
                    "version": pack.version,
                }
            ),
        },
        review_state="reviewed",
        approval_state="approved",
        rights_status="provided",
        badge="Reviewed",
        evidence_tier="build_backed",
    )


def _step_provenance(
    pack: ContentPack, blueprint: GameBlueprint, step_id: str
) -> Provenance:
    return Provenance(
        klass="source_step",
        source_kind="build_guide",
        locator={
            "blueprint_id": blueprint.blueprint_id,
            "step_id": step_id,
            "hash": canonical_hash(
                {
                    "blueprint_id": blueprint.blueprint_id,
                    "step_id": step_id,
                    "version": pack.version,
                }
            ),
        },
        review_state="reviewed",
        approval_state="approved",
        rights_status="provided",
        badge="Reviewed",
        evidence_tier="build_backed",
    )


def composition_from_blueprint(
    blueprint: GameBlueprint, pack: ContentPack | None = None
) -> Composition:
    pack = pack or default_content_pack()
    tier: EvidenceTier = "build_backed"
    parts = tuple(
        InlinePart(
            part_id=part.part_id,
            name=part.name,
            quantity=part.quantity,
            role=part.role,
            color=part.color,
            color_critical=part.color_critical,
            confidence_band=part.confidence_band,
            provenance=(_part_provenance(pack, blueprint, index),),
        )
        for index, part in enumerate(blueprint.parts, start=1)
    )
    steps = tuple(
        InlineStep(
            step_id=step.step_id or f"bp-{blueprint.blueprint_id}-{index}",
            instruction=step.instruction,
            verification=step.verification,
            requirement_roles=step.requirement_roles,
            provenance=step.provenance
            or (
                _step_provenance(
                    pack,
                    blueprint,
                    step.step_id or f"bp-{blueprint.blueprint_id}-{index}",
                ),
            ),
        )
        for index, step in enumerate(blueprint.steps, start=1)
    )
    test = InlineStep(
        step_id="test-run",
        instruction=blueprint.test_instruction,
        verification=blueprint.test_verification,
        provenance=blueprint.test_provenance
        or (_step_provenance(pack, blueprint, "test-run"),),
    )
    return Composition(
        composition_id=f"seed-blueprint-{blueprint.blueprint_id}",
        pattern_id=blueprint.pattern_id,
        kit_id="content-pack",
        theme_id=blueprint.blueprint_id,
        twist_id="blueprint",
        title=blueprint.title,
        summary=blueprint.summary,
        goal=blueprint.goal,
        rules=blueprint.rules,
        keywords=(),
        session_number=blueprint.session_number,
        evidence_tier=tier,
        build_backed=True,
        inline_parts=parts,
        inline_steps=steps,
        inline_test=test,
        include_test_step=False,
        session_title=blueprint.session_title,
        core_values=blueprint.core_values,
        review_state="reviewed",
    )


def blueprint_draft(
    blueprint: GameBlueprint,
    inventory: InventorySnapshot,
    *,
    age_band: AgeBand = "builder",
    content_version: str = "1.0.0",
    purpose: Purpose = "game",
) -> BuildDraft:
    return BuildDraft(
        draft_id=None,
        session_number=blueprint.session_number,
        purpose=purpose,
        pattern_id=blueprint.pattern_id,
        seed_id=f"seed-blueprint-{blueprint.blueprint_id}",
        age_band=age_band,
        choice_path=(),
        material_choices=(),
        plan_id=None,
        plan_version=1,
        plan_hash=None,
        content_version=content_version,
        inventory_snapshot_id=inventory.snapshot_id,
    )


def compose_blueprint(
    blueprint: GameBlueprint,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    *,
    draft: BuildDraft | None = None,
    pack: ContentPack | None = None,
    choices: Mapping[str, str] | None = None,
) -> BuildPlan:
    """Validate a blueprint and compose the shared plan shape.

    The caller is build logic or a coach-authored source. Nothing here makes a
    model call, and every part identity must already exist in the reviewed
    catalog.
    """
    errors = validate_blueprint(blueprint)
    if errors:
        raise BuildLabError("invalid_blueprint", "; ".join(errors))
    pack = pack or default_content_pack()
    draft = draft or blueprint_draft(blueprint, inventory)
    return compose_recipe(
        composition_from_blueprint(blueprint, pack),
        pack,
        inventory,
        child,
        draft,
        choices,
    )
