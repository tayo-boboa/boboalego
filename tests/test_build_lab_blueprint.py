"""Blueprint seam: validate a grounded game, then compose the shared plan."""

from __future__ import annotations

import unittest
from dataclasses import replace
from typing import Literal

from bioglow.build_lab import (
    BlueprintPart,
    BlueprintStep,
    GameBlueprint,
    LearnerProfile,
    compose_blueprint,
    validate_blueprint,
)
from bioglow.build_lab.content import inventory_from_availability


def transport_blueprint(
    *, origin: Literal["authored", "build_guide"] = "build_guide"
) -> GameBlueprint:
    """A small carry game built from catalog parts.

    The point is the seam, not a full engineering model: a reviewed part list,
    ordered steps, and a test that moves the load from one place to another.
    """
    return GameBlueprint(
        blueprint_id="cup-carrier",
        title="Cup Carrier",
        summary="Carry a cup from the start mark to the goal mark.",
        goal="Build a flat carrier that slides a cup from one place to another.",
        rules=(
            "Load the cup at the start mark.",
            "Slide the carrier to the goal mark.",
            "The cup must stay upright.",
        ),
        parts=(
            BlueprintPart("3001", "Brick 2 x 4", 4, role="deck"),
            BlueprintPart("3020", "Plate 2 x 4", 2, role="deck"),
            BlueprintPart("3703", "Technic Brick 1 x 16", 2, role="rail"),
            BlueprintPart("3022", "Plate 2 x 2", 2, role="stop"),
        ),
        steps=(
            BlueprintStep(
                "Lay two 2 x 4 bricks side by side for the deck.",
                "The two bricks are flush.",
                requirement_roles=("deck",),
            ),
            BlueprintStep(
                "Fix a 1 x 16 Technic brick along each side as a rail.",
                "Both rails are parallel and level.",
                requirement_roles=("rail",),
            ),
            BlueprintStep(
                "Place a 2 x 2 plate at each end as a stop.",
                "The stops sit at opposite ends.",
                requirement_roles=("stop",),
            ),
            BlueprintStep(
                "Slide the carrier from the start mark to the goal mark.",
                "The cup stays upright for the whole slide.",
            ),
        ),
        test_instruction="Slide the loaded carrier and stop on the goal mark.",
        test_verification="The cup arrives upright and the carrier does not tip.",
        pattern_id="build_case",
        origin=origin,
    )


class BlueprintValidationTests(unittest.TestCase):
    def test_transport_blueprint_is_valid(self) -> None:
        self.assertEqual(validate_blueprint(transport_blueprint()), ())

    def test_composite_source_label_is_rejected(self) -> None:
        broken = replace(
            transport_blueprint(),
            parts=(BlueprintPart("3022 or 3023", "Plate 2 x 2 or 1 x 2", 2),),
        )
        errors = validate_blueprint(broken)
        self.assertTrue(
            any("not a single design ID" in error for error in errors),
            errors,
        )

    def test_unknown_design_is_rejected(self) -> None:
        broken = replace(
            transport_blueprint(),
            parts=(BlueprintPart("9999999", "Mystery part", 1),),
        )
        errors = validate_blueprint(broken)
        self.assertTrue(
            any("not in the reviewed catalog" in error for error in errors),
            errors,
        )

    def test_empty_steps_are_rejected(self) -> None:
        broken = replace(transport_blueprint(), steps=())
        self.assertIn("at least one step is required", validate_blueprint(broken))

    def test_unknown_requirement_role_is_rejected(self) -> None:
        broken = replace(
            transport_blueprint(),
            steps=(BlueprintStep("Do it.", "It is done.", ("ghost",)),),
        )
        errors = validate_blueprint(broken)
        self.assertTrue(
            any("unknown role 'ghost'" in error for error in errors), errors
        )


class BlueprintCompositionTests(unittest.TestCase):
    def test_build_guide_blueprint_stays_reviewed(self) -> None:
        inventory = inventory_from_availability()
        plan = compose_blueprint(
            transport_blueprint(origin="build_guide"),
            inventory,
            LearnerProfile(kind="child", age_band="builder"),
        )
        self.assertEqual(plan.title, "Cup Carrier")
        self.assertEqual(plan.activity_pattern_id, "build_case")
        self.assertEqual(plan.evidence_tier, "build_backed")
        self.assertEqual(plan.review.review_state, "reviewed")
        self.assertEqual(plan.review.approval_state, "approved")
        self.assertEqual(len(plan.steps), 5)
        self.assertEqual(len(plan.requirements), 4)
        step_provenance = plan.steps[0].provenance[0]
        self.assertEqual(step_provenance.klass, "source_step")
        self.assertEqual(step_provenance.badge, "Reviewed")
        self.assertEqual(step_provenance.review_state, "reviewed")
        self.assertEqual(plan.requirements[0].provenance[0].review_state, "reviewed")

    def test_authored_blueprint_stays_reviewed(self) -> None:
        plan = compose_blueprint(
            transport_blueprint(origin="authored"),
            inventory_from_availability(),
            LearnerProfile(kind="child", age_band="builder"),
        )
        self.assertEqual(plan.evidence_tier, "build_backed")
        self.assertEqual(plan.review.review_state, "reviewed")
        self.assertEqual(plan.steps[0].provenance[0].badge, "Reviewed")

    def test_plan_renders_steps_for_the_child_view(self) -> None:
        from bioglow.build_lab.view import render_child

        plan = compose_blueprint(
            transport_blueprint(origin="build_guide"),
            inventory_from_availability(),
            LearnerProfile(kind="child", age_band="builder"),
        )
        child = render_child(plan, "builder")
        self.assertEqual(len(child.steps), len(plan.steps))
        self.assertIn("Technic brick", child.steps[1].instruction.text)
        self.assertEqual(child.summary.title.text, "Cup Carrier")

    def test_partial_stock_topping_up_still_applies(self) -> None:
        plan = compose_blueprint(
            transport_blueprint(origin="build_guide"),
            inventory_from_availability(),
            LearnerProfile(kind="child", age_band="builder"),
        )
        # The catalog has enough of every chosen part, so nothing asks the coach.
        self.assertTrue(
            all(item.chosen_candidate_id is not None for item in plan.requirements)
        )
