"""Adapt a grounded game blueprint's wording.

The build logic owns the parts and the step order. A reasoning agent may only
rewrite the title, summary, goal, rules, and the wording of the existing steps.
It cannot add or remove a part, reorder a step, or invent a design ID. The
adapted plan keeps the grounded provenance and adds an ``Adapted wording``
marker to each step.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Protocol

from bioglow.build_lab.blueprint import GameBlueprint
from bioglow.build_lab.resolver import canonical_hash
from bioglow.build_lab.types import BuildLabError, Provenance


class AdaptationProvider(Protocol):
    """A host-supplied wording adapter.

    It receives a grounded blueprint and returns wording only. The default
    provider is ``NullAdaptationProvider``; the engine never calls a model.
    """

    provider_id: str

    def adapt(
        self, grounded: GameBlueprint, text: str
    ) -> GameAdaptation | None: ...


@dataclass(frozen=True)
class NullAdaptationProvider:
    """Deterministic default: no adapter, no model call."""

    provider_id: str = "null"

    def adapt(
        self, grounded: GameBlueprint, text: str
    ) -> GameAdaptation | None:
        return None


@dataclass(frozen=True)
class StepWording:
    step_id: str
    instruction: str
    verification: str


@dataclass(frozen=True)
class GameAdaptation:
    title: str
    summary: str
    goal: str
    rules: tuple[str, ...]
    steps: tuple[StepWording, ...]
    test_instruction: str
    test_verification: str
    adapted_by: str = "agent"


def validate_adaptation(
    grounded: GameBlueprint, adaptation: GameAdaptation
) -> tuple[str, ...]:
    errors: list[str] = []
    for field in ("title", "summary", "goal", "test_instruction", "test_verification"):
        if not str(getattr(adaptation, field)).strip():
            errors.append(f"{field} is required")
    if not adaptation.rules:
        errors.append("at least one rule is required")
    grounded_ids = [step.step_id for step in grounded.steps]
    if any(step_id is None for step_id in grounded_ids):
        errors.append("grounded steps need step IDs before adaptation")
        return tuple(errors)
    if len(adaptation.steps) != len(grounded.steps):
        errors.append(
            "the adaptation must rewrite every grounded step and no others"
        )
        return tuple(errors)
    if [step.step_id for step in adaptation.steps] != grounded_ids:
        errors.append("adapted step IDs must match the grounded order")
    for index, step in enumerate(adaptation.steps, start=1):
        if not step.instruction.strip():
            errors.append(f"adapted step {index} has no instruction")
        if not step.verification.strip():
            errors.append(f"adapted step {index} has no verification")
    return tuple(errors)


def _adaptation_provenance(
    grounded: GameBlueprint, adaptation: GameAdaptation, step_id: str
) -> Provenance:
    return Provenance(
        klass="child_extra",
        source_kind=None,
        locator={
            "blueprint_id": grounded.blueprint_id,
            "step_id": step_id,
            "adapted_by": adaptation.adapted_by,
            "hash": canonical_hash(
                {
                    "blueprint_id": grounded.blueprint_id,
                    "step_id": step_id,
                    "adapted_by": adaptation.adapted_by,
                }
            ),
        },
        review_state="needs_review",
        approval_state="pending",
        rights_status=None,
        badge="Adapted wording",
        evidence_tier="build_backed",
    )


def adapt_blueprint(
    grounded: GameBlueprint, adaptation: GameAdaptation
) -> GameBlueprint:
    """Return a grounded blueprint with only its wording changed."""
    errors = validate_adaptation(grounded, adaptation)
    if errors:
        raise BuildLabError("invalid_adaptation", "; ".join(errors))
    steps = tuple(
        replace(
            base,
            instruction=wording.instruction,
            verification=wording.verification,
            provenance=(
                *base.provenance,
                _adaptation_provenance(grounded, adaptation, base.step_id or ""),
            ),
        )
        for base, wording in zip(grounded.steps, adaptation.steps, strict=True)
    )
    return replace(
        grounded,
        title=adaptation.title,
        summary=adaptation.summary,
        goal=adaptation.goal,
        rules=adaptation.rules,
        steps=steps,
        test_instruction=adaptation.test_instruction,
        test_verification=adaptation.test_verification,
        adapted_by=adaptation.adapted_by,
        test_provenance=(
            *grounded.test_provenance,
            _adaptation_provenance(grounded, adaptation, "test-run"),
        ),
    )
