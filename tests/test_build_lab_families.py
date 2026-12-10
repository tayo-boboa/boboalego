"""Reviewed game-family routing sits in front of loose pattern aliases."""

from __future__ import annotations

import unittest

from bioglow.build_lab import (
    BuildLabAction,
    BuildLabRequest,
    BuildLabSession,
    ContentRef,
    LearnerProfile,
    apply_action,
    find_segment,
    rank_grounded_games,
    start_session,
)
from bioglow.build_lab.content import inventory_from_availability


def request() -> BuildLabRequest:
    return BuildLabRequest(
        session_id="family-session",
        session_number=5,
        purpose="game",
        learner=LearnerProfile(kind="child", age_band="builder"),
        content=ContentRef("t041-build-lab", "1.0.0"),
        inventory=inventory_from_availability(),
    )


def describe(text: str) -> BuildLabSession:
    return apply_action(
        start_session(request()), BuildLabAction("describe_game", text=text)
    )


class FamilyRoutingTests(unittest.TestCase):
    def test_transport_phrase_reaches_the_crane_game(self) -> None:
        session = describe(
            "I want a game that can lift an object from one place to another"
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(
            session.draft.seed_id, "seed-crane-lever-session-5"
        )
        self.assertEqual(session.draft.pattern_id, "target_aim")
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "matched")
        self.assertEqual(session.describe["family_id"], "transport")
        self.assertEqual(
            session.describe["nearest_pattern_id"], "target_aim"
        )

    def test_transport_plan_has_a_lift_and_a_target(self) -> None:
        session = describe(
            "a game to move objects from one place to another"
        )
        while session.question is not None and session.state != "ready":
            session = apply_action(
                session,
                BuildLabAction(
                    "answer_turn",
                    choice_id=session.question.choices[0].choice_id,
                ),
            )
        plan = session.plan
        assert plan is not None
        self.assertEqual(plan.title, "Crane Lever")
        self.assertEqual(plan.activity_pattern_id, "target_aim")
        self.assertEqual(len(plan.steps), 11)
        self.assertIn("target", plan.goal.text.lower())

    def test_pick_up_for_disposal_reaches_the_crane_game(self) -> None:
        session = describe(
            "I need a game to pick up dead animals for disposal"
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(
            session.draft.seed_id, "seed-crane-lever-session-5"
        )
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "matched")
        self.assertEqual(session.describe["family_id"], "transport")

    def test_school_pickup_is_a_ride_not_a_lift(self) -> None:
        session = describe("I need a game to pick up kids from school")
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-build-big-bus")
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "matched")
        self.assertEqual(session.describe["family_id"], "vehicle")

    def test_passenger_pickup_without_a_phrase_reaches_the_bus(self) -> None:
        # The passenger noun is enough evidence; the text need not contain a
        # reviewed "school bus" style phrase.
        session = describe("I need a game to pick up friends from their house")
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-build-big-bus")
        assert session.describe is not None
        self.assertEqual(session.describe["family_id"], "vehicle")
        matches = session.describe["matches"]
        assert isinstance(matches, list)
        self.assertIn("passenger_pickup", matches[0]["matched"])

    def test_family_seed_and_grounded_build_agree(self) -> None:
        # Bobsled has step-level pages the segment cutter cannot use, so the
        # family must not route to it while grounding chooses the bus.
        session = describe("a game to drive a truck")
        segment = find_segment(
            "a game to drive a truck", inventory_from_availability()
        )
        assert segment is not None
        self.assertEqual(
            session.draft.seed_id, f"seed-build-{segment.build_id}"
        )

    def test_joined_pickup_spelling_still_reaches_a_vehicle(self) -> None:
        text = "I game to pickup my friends with a car"
        session = describe(text)
        assert session.describe is not None
        self.assertEqual(session.describe["family_id"], "vehicle")
        candidates = rank_grounded_games(
            text, inventory_from_availability(), request().learner
        )
        segment = next(
            candidate.segment
            for candidate in candidates
            if candidate.segment.build_id == "race-car"
        )
        self.assertEqual(
            session.draft.seed_id, f"seed-build-{segment.build_id}"
        )

    def test_describe_surfaces_ranked_build_segments(self) -> None:
        session = describe("I need a game to pick up kids from school")
        assert session.describe is not None
        ranking = session.describe["ranking"]
        self.assertIsInstance(ranking, list)
        assert isinstance(ranking, list)
        self.assertGreaterEqual(len(ranking), 2)
        first = ranking[0]
        assert isinstance(first, dict)
        self.assertEqual(first["build_id"], "big-bus")
        self.assertIn("ride", first["matched_capabilities"])
        self.assertIn("candidate_id", first)
        parts = first["parts"]
        assert isinstance(parts, list)
        self.assertTrue(parts)
        requirements = first["requirements"]
        assert isinstance(requirements, list)
        self.assertTrue(requirements)
        steps = first["steps"]
        assert isinstance(steps, list)
        self.assertTrue(steps)
        self.assertIn("instruction", steps[0])
        selection = session.describe["candidate_selection"]
        assert isinstance(selection, dict)
        self.assertEqual(selection["owner"], "reasoning_layer")
        self.assertEqual(selection["select_by"], "candidate_id")
        self.assertEqual(selection["status"], "pending")
        self.assertEqual(
            selection["provisional_session_seed_id"], session.draft.seed_id
        )

    def test_lift_words_still_reach_the_rescue_lift(self) -> None:
        for text in ("lift objects", "rescue lift", "lift a heavy box"):
            with self.subTest(text=text):
                session = describe(text)
                self.assertEqual(
                    session.draft.seed_id, "seed-rescue-lift-session-5"
                )

    def test_give_friend_a_ride_reaches_the_bus(self) -> None:
        text = "game to give my friend a ride to school"
        session = describe(text)
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-build-big-bus")
        assert session.describe is not None
        self.assertEqual(session.describe["family_id"], "vehicle")
        matches = session.describe["matches"]
        assert isinstance(matches, list)
        self.assertIn("passenger_ride", matches[0]["matched"])

    def test_human_transport_surfaces_bus_and_car_candidates(self) -> None:
        session = describe(
            "game to transport patient to hospital with ambulance"
        )
        assert session.describe is not None
        ranking = session.describe["ranking"]
        assert isinstance(ranking, list)
        build_ids = {
            candidate["build_id"]
            for candidate in ranking
            if isinstance(candidate, dict)
        }
        self.assertIn("big-bus", build_ids)
        self.assertIn("race-car", build_ids)

    def test_amusement_ride_does_not_become_a_passenger_vehicle(self) -> None:
        session = describe("give my friend a ride on a carousel")
        self.assertNotEqual(session.draft.seed_id, "seed-build-big-bus")

    def test_pickup_injured_animal_reaches_rescue_lift_by_capability(
        self,
    ) -> None:
        session = describe("I need a game to pick up injured animal")
        self.assertEqual(session.state, "shaping")
        self.assertEqual(
            session.draft.seed_id, "seed-rescue-lift-session-5"
        )
        assert session.describe is not None
        self.assertEqual(session.describe["family_id"], "rescue_lift")
        matches = session.describe["matches"]
        assert isinstance(matches, list)
        self.assertIn("capability:hold", matches[0]["matched"])
        self.assertIn("capability:lift", matches[0]["matched"])


if __name__ == "__main__":
    unittest.main()
