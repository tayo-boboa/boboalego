"""Compose a BuildLabSession's current plan through the recipe composer."""

from __future__ import annotations

from dataclasses import asdict, replace

from bioglow.build_lab.content import default_content_pack
from bioglow.build_lab.recipe import compose_recipe
from bioglow.build_lab.resolver import canonical_hash
from bioglow.build_lab.types import (
    BuildLabError,
    BuildLabSession,
    BuildPlan,
    ExtendIdea,
    Provenance,
)


def compose_plan(session: BuildLabSession) -> BuildPlan:
    pack = default_content_pack()
    seed = pack.seed(session.draft.seed_id)
    composition = next(
        (
            item
            for item in pack.compositions
            if item.composition_id == seed.seed_id
        ),
        None,
    )
    if composition is None:
        raise BuildLabError(
            "content_missing",
            f"no composition for {seed.seed_id}",
        )
    plan = compose_recipe(
        composition,
        pack,
        session.request.inventory,
        session.request.learner,
        session.draft,
        dict(session.material_choices),
    )
    if session.extend_text:
        plan = replace(
            plan,
            extend=(
                ExtendIdea(
                    idea_id="extra-1",
                    text=session.extend_text,
                    extra=True,
                    applies_to_step_id=None,
                    replaces=False,
                    provenance=(
                        Provenance(
                            klass="child_extra",
                            source_kind=None,
                            locator={
                                "plan_id": plan.plan_id,
                                "draft_id": session.draft.draft_id,
                                "created_by": "child",
                            },
                            review_state=None,
                            approval_state=None,
                            rights_status=None,
                            badge="Extra",
                            evidence_tier=plan.evidence_tier,
                        ),
                    ),
                ),
            ),
        )
    return plan


def plan_hash(plan: BuildPlan) -> str:
    return canonical_hash(asdict(plan))
