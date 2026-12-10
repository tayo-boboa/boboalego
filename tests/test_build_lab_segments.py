"""Build logic grounds a segment; the agent only adapts its wording."""

from __future__ import annotations

import unittest

from bioglow.build_lab import (
    BuildLabError,
    GameAdaptation,
    LearnerProfile,
    NullAdaptationProvider,
    SegmentMatch,
    StepWording,
    adapt_blueprint,
    compose_blueprint,
    find_segment,
    ground_game,
    rank_grounded_games,
    rank_segments,
    validate_adaptation,
)
from bioglow.build_lab.content import inventory_from_availability


def child() -> LearnerProfile:
    return LearnerProfile(kind="child", age_band="builder")


def segment_for(text: str) -> SegmentMatch:
    segment = find_segment(text, inventory_from_availability())
    assert segment is not None
    return segment


def adaptation_for(
    segment: SegmentMatch, *, title: str = "Cup Lift"
) -> GameAdaptation:
    blueprint = segment.blueprint
    return GameAdaptation(
        title=title,
        summary="Lift a cup and set it down on the goal mark.",
        goal="Move a cup from the start mark to the goal mark with the lever.",
        rules=(
            "Load the cup on the short end.",
            "Press the long end once.",
            "Set the cup on the goal mark.",
        ),
        steps=tuple(
            StepWording(
                step_id=step.step_id or "",
                instruction=f"Game step: {step.instruction}",
                verification=step.verification,
            )
            for step in blueprint.steps
        ),
        test_instruction="Press the long end once and set the cup on the goal.",
        test_verification="The cup lifts and lands on the goal mark.",
    )


class SegmentGroundingTests(unittest.TestCase):
    def test_transport_request_grounds_on_the_lever_build(self) -> None:
        segment = segment_for(
            "I want a game that can lift an object from one place to another"
        )
        self.assertEqual(segment.build_id, "levers")
        self.assertIn(10, segment.pages)
        self.assertGreaterEqual(len(segment.pages), 3)
        self.assertEqual(len(segment.blueprint.steps), len(segment.pages))
        self.assertIn(
            "movable arm", segment.blueprint.steps[-1].instruction.lower()
        )
        part_ids = {part.part_id for part in segment.blueprint.parts}
        self.assertIn("3703", part_ids)
        self.assertTrue(all(part.quantity > 0 for part in segment.blueprint.parts))

    def test_ground_game_returns_steps_and_resolved_materials(self) -> None:
        grounded = ground_game(
            "I want a game that can lift an object from one place to another",
            inventory_from_availability(),
            child(),
        )
        assert grounded is not None
        self.assertEqual(grounded.segment.build_id, "levers")
        self.assertEqual(
            len(grounded.plan.requirements), len(grounded.segment.blueprint.parts)
        )
        coach = [
            item
            for item in grounded.plan.requirements
            if item.chosen_candidate_id is None
        ]
        # The page row for 4032a is below_threshold, so it must not be claimed.
        self.assertEqual([item.part_id for item in coach], ["4032a"])
        self.assertEqual(coach[0].missing, 2)
        self.assertTrue(
            all(
                item.chosen_candidate_id is not None
                for item in grounded.plan.requirements
                if item.part_id != "4032a"
            )
        )

    def test_bus_game_grounds_on_the_whole_build(self) -> None:
        segment = segment_for(
            "I need a game to build bus that will make stops to allow people in "
            "and continue to location"
        )
        self.assertEqual(segment.build_id, "big-bus")
        self.assertEqual(segment.pages, tuple(range(1, 44)))
        self.assertEqual(len(segment.blueprint.steps), 43)
        texts = " ".join(
            step.instruction.lower() for step in segment.blueprint.steps
        )
        self.assertIn("passenger", texts)
        self.assertIn("marker", texts)
        part_ids = {part.part_id for part in segment.blueprint.parts}
        self.assertIn("24312", part_ids)
        self.assertIn("3004", part_ids)
        ground = ground_game(
            "I need a game to build bus that will make stops to allow people in "
            "and continue to location",
            inventory_from_availability(),
            child(),
        )
        assert ground is not None
        self.assertEqual(len(ground.plan.requirements), 22)
        missing = {
            item.part_id
            for item in ground.plan.requirements
            if item.missing
        }
        # 2654 is below_threshold and 30145 is genuinely short.
        self.assertEqual(missing, {"2654", "30145"})
        coach = next(
            item for item in ground.plan.requirements if item.part_id == "2654"
        )
        self.assertIsNone(coach.chosen_candidate_id)

    def test_school_pickup_grounds_on_the_bus(self) -> None:
        # "pick up" here means collect passengers, not lift an object.
        segment = segment_for("I need a game to pick up kids from school")
        self.assertEqual(segment.build_id, "big-bus")
        self.assertIn("ride", segment.matched_capabilities)

    def test_school_ride_grounds_on_the_bus(self) -> None:
        text = "game to give my friend a ride to school"
        segment = segment_for(text)
        self.assertEqual(segment.build_id, "big-bus")
        self.assertIn("ride", segment.matched_capabilities)
        grounded = ground_game(
            text, inventory_from_availability(), child()
        )
        assert grounded is not None
        self.assertEqual(grounded.plan.title, "Big Bus")
        self.assertTrue(
            all((item.missing or 0) == 0 for item in grounded.plan.requirements)
        )

    def test_reasoning_layer_can_select_a_ranked_grounded_candidate(self) -> None:
        text = "game to give my friend a ride to school"
        candidates = rank_grounded_games(
            text, inventory_from_availability(), child()
        )
        self.assertGreaterEqual(len(candidates), 2)
        self.assertEqual(candidates[0].segment.build_id, "big-bus")
        alternate = candidates[1]
        selected = ground_game(
            text,
            inventory_from_availability(),
            child(),
            candidate_id=alternate.segment.blueprint.blueprint_id,
        )
        assert selected is not None
        self.assertEqual(
            selected.segment.blueprint.blueprint_id,
            alternate.segment.blueprint.blueprint_id,
        )
        self.assertEqual(selected.plan.requirements, alternate.plan.requirements)

    def test_candidate_set_includes_a_distinct_ride_mechanism(self) -> None:
        candidates = rank_grounded_games(
            "give my friend a ride",
            inventory_from_availability(),
            child(),
        )
        build_ids = {candidate.segment.build_id for candidate in candidates}
        self.assertIn("big-bus", build_ids)
        self.assertIn("twirling-teacups", build_ids)
        carousel = next(
            candidate
            for candidate in candidates
            if candidate.segment.build_id == "twirling-teacups"
        )
        selected = ground_game(
            "give my friend a ride",
            inventory_from_availability(),
            child(),
            candidate_id=carousel.segment.blueprint.blueprint_id,
        )
        assert selected is not None
        self.assertEqual(selected.segment.build_id, "twirling-teacups")

    def test_nonhuman_transport_surfaces_lift_pulley_and_utility_carrier(
        self,
    ) -> None:
        candidates = rank_grounded_games(
            "game to move a box",
            inventory_from_availability(),
            child(),
        )
        build_ids = {candidate.segment.build_id for candidate in candidates}
        self.assertTrue({"levers", "pulleys", "cable-car"} <= build_ids)

    def test_rescue_game_grounds_on_the_whole_lift_build(self) -> None:
        # The rescue family declares whole_build because the game needs the
        # complete lifting mechanism, not only the foundation window.
        for text in (
            "I need a game to rescue an injured animal",
            "I need a game to pick up injured animal",
        ):
            with self.subTest(text=text):
                segment = segment_for(text)
                self.assertEqual(segment.build_id, "weightlifter")
                self.assertEqual(segment.pages, tuple(range(68, 88)))
                self.assertEqual(len(segment.blueprint.steps), 20)
                grounded = ground_game(
                    text, inventory_from_availability(), child()
                )
                assert grounded is not None
                self.assertEqual(grounded.plan.title, "Weightlifter")
                self.assertEqual(
                    len(grounded.plan.requirements),
                    len(segment.blueprint.parts),
                )
                self.assertTrue(
                    all(
                        (item.missing or 0) == 0
                        for item in grounded.plan.requirements
                    )
                )

    def test_rank_segments_returns_grounded_candidates_in_order(self) -> None:
        segments = rank_segments(
            "I need a game to pick up dead animals for disposal",
            inventory_from_availability(),
        )
        self.assertEqual(segments[0].build_id, "weightlifter")
        self.assertIn("levers", {segment.build_id for segment in segments})
        self.assertTrue(
            all(segment.blueprint.steps for segment in segments)
        )

    def test_car_request_grounds_on_the_race_car_chassis(self) -> None:
        segment = segment_for(
            "I need a game to build a car that can move front and backwards"
        )
        self.assertEqual(segment.build_id, "race-car")
        self.assertEqual(segment.pages, (16, 17, 18))
        part_ids = {part.part_id for part in segment.blueprint.parts}
        self.assertIn("55981", part_ids)
        self.assertIn("56898", part_ids)
        self.assertEqual(len(segment.blueprint.steps), 3)

    def test_car_adaptation_adds_a_direction_rule_without_new_parts(self) -> None:
        segment = segment_for(
            "I need a game to build a car that can move front and backwards"
        )
        adaptation = GameAdaptation(
            title="Forward and Back",
            summary="Build a car and roll it forward and backward.",
            goal="Push the car forward, then pull it back.",
            rules=(
                "Push the car forward.",
                "Pull it back to the start.",
                "Both wheels turn in both directions.",
            ),
            steps=tuple(
                StepWording(
                    step_id=step.step_id or "",
                    instruction=step.instruction,
                    verification=step.verification,
                )
                for step in segment.blueprint.steps
            ),
            test_instruction="Push the car forward and pull it back.",
            test_verification="Both wheels turn forward and backward.",
        )
        adapted = adapt_blueprint(segment.blueprint, adaptation)
        self.assertEqual(adapted.parts, segment.blueprint.parts)
        plan = compose_blueprint(
            adapted, inventory_from_availability(), child()
        )
        self.assertEqual(plan.title, "Forward and Back")
        self.assertEqual(
            len(plan.requirements), len(segment.blueprint.parts)
        )
        self.assertTrue(
            all((item.missing or 0) == 0 for item in plan.requirements)
        )

    def test_pick_up_for_disposal_grounds_on_the_lever_build(self) -> None:
        # "pick up" is a lift; the disposal wording is transport. The topic
        # noun "animal" must not win over the gameplay evidence.
        text = "I need a game to pick up dead animals for disposal"
        candidates = rank_grounded_games(
            text, inventory_from_availability(), child()
        )
        lever_candidate = next(
            candidate
            for candidate in candidates
            if candidate.segment.build_id == "levers"
        )
        segment = lever_candidate.segment
        self.assertEqual(segment.build_id, "levers")
        self.assertIn("lift", segment.matched_capabilities)
        grounded = ground_game(
            text,
            inventory_from_availability(),
            child(),
            candidate_id=segment.blueprint.blueprint_id,
        )
        assert grounded is not None
        self.assertEqual(grounded.plan.title, "Levers")
        gaps = [
            item.part_id
            for item in grounded.plan.requirements
            if item.missing
        ]
        self.assertEqual(gaps, ["4032a"])

    def test_vet_transport_request_grounds_on_the_routed_lever_build(self) -> None:
        # The family routes this to the Crane Lever seed, whose source build is
        # levers. Grounding must agree with that route instead of picking a
        # higher-scoring unrelated build.
        text = "I need a game to transport an injured animal to the vet"
        segment = segment_for(text)
        self.assertEqual(segment.build_id, "levers")
        self.assertIn(10, segment.pages)
        below = next(
            part for part in segment.blueprint.parts if part.part_id == "4032a"
        )
        self.assertEqual(below.confidence_band, "below_threshold")
        grounded = ground_game(
            text, inventory_from_availability(), child()
        )
        assert grounded is not None
        requirement = next(
            item
            for item in grounded.plan.requirements
            if item.part_id == "4032a"
        )
        self.assertIsNone(requirement.chosen_candidate_id)
        self.assertEqual(requirement.missing, 2)
        self.assertEqual(requirement.draw_line, "Ask your coach.")

    def test_grounded_segment_composes_with_resolved_parts(self) -> None:
        segment = segment_for("a game that carries things from one place to another")
        plan = compose_blueprint(
            segment.blueprint, inventory_from_availability(), child()
        )
        self.assertEqual(plan.title, "Levers")
        self.assertEqual(plan.evidence_tier, "build_backed")
        self.assertEqual(plan.review.review_state, "reviewed")
        self.assertGreater(len(plan.requirements), 0)
        self.assertEqual(len(plan.steps), len(segment.pages) + 1)
        coach = [
            item
            for item in plan.requirements
            if item.chosen_candidate_id is None
        ]
        self.assertEqual([item.part_id for item in coach], ["4032a"])
        self.assertEqual(coach[0].missing, 2)


class AdaptationTests(unittest.TestCase):
    def test_adaptation_rewrites_wording_and_keeps_parts(self) -> None:
        segment = segment_for(
            "I want a game that can lift an object from one place to another"
        )
        grounded = segment.blueprint
        adaptation = adaptation_for(segment)
        self.assertEqual(validate_adaptation(grounded, adaptation), ())
        adapted = adapt_blueprint(grounded, adaptation)
        self.assertEqual(adapted.title, "Cup Lift")
        self.assertEqual(adapted.parts, grounded.parts)
        self.assertEqual(
            [step.step_id for step in adapted.steps],
            [step.step_id for step in grounded.steps],
        )
        self.assertTrue(
            adapted.steps[0].instruction.startswith("Game step:")
        )

    def test_adapted_plan_stays_grounded_and_records_the_wording(self) -> None:
        segment = segment_for(
            "I want a game that can lift an object from one place to another"
        )
        adapted = adapt_blueprint(segment.blueprint, adaptation_for(segment))
        plan = compose_blueprint(
            adapted, inventory_from_availability(), child()
        )
        self.assertEqual(plan.title, "Cup Lift")
        self.assertEqual(plan.evidence_tier, "build_backed")
        self.assertEqual(plan.review.review_state, "reviewed")
        self.assertTrue(
            plan.steps[0].instruction.startswith("Game step:")
        )
        badges = [item.badge for item in plan.steps[0].provenance]
        self.assertIn("Reviewed", badges)
        self.assertIn("Adapted wording", badges)
        self.assertIn(
            "Adapted wording",
            [item.badge for item in plan.steps[-1].provenance],
        )
        self.assertEqual(
            [item.part_id for item in plan.requirements],
            [part.part_id for part in segment.blueprint.parts],
        )

    def test_adaptation_cannot_reorder_or_add_a_step(self) -> None:
        segment = segment_for("a game to move objects from one place to another")
        grounded = segment.blueprint
        adaptation = adaptation_for(segment)
        short = GameAdaptation(
            title=adaptation.title,
            summary=adaptation.summary,
            goal=adaptation.goal,
            rules=adaptation.rules,
            steps=adaptation.steps[:-1],
            test_instruction=adaptation.test_instruction,
            test_verification=adaptation.test_verification,
        )
        with self.assertRaises(BuildLabError):
            adapt_blueprint(grounded, short)

    def test_adaptation_cannot_change_a_step_id(self) -> None:
        segment = segment_for("a game to move objects from one place to another")
        adaptation = adaptation_for(segment)
        steps = list(adaptation.steps)
        steps[0] = StepWording(
            step_id="invented-step",
            instruction=steps[0].instruction,
            verification=steps[0].verification,
        )
        broken = GameAdaptation(
            title=adaptation.title,
            summary=adaptation.summary,
            goal=adaptation.goal,
            rules=adaptation.rules,
            steps=tuple(steps),
            test_instruction=adaptation.test_instruction,
            test_verification=adaptation.test_verification,
        )
        with self.assertRaises(BuildLabError):
            adapt_blueprint(segment.blueprint, broken)


class NullAdaptationProviderTests(unittest.TestCase):
    def test_null_provider_never_adapts(self) -> None:
        segment = segment_for(
            "I want a game that can lift an object from one place to another"
        )
        provider = NullAdaptationProvider()
        self.assertEqual(provider.provider_id, "null")
        self.assertIsNone(
            provider.adapt(segment.blueprint, "a cup game")
        )


if __name__ == "__main__":
    unittest.main()
