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

    def test_lift_words_still_reach_the_rescue_lift(self) -> None:
        for text in ("lift objects", "rescue lift", "lift a heavy box"):
            with self.subTest(text=text):
                session = describe(text)
                self.assertEqual(
                    session.draft.seed_id, "seed-rescue-lift-session-5"
                )


if __name__ == "__main__":
    unittest.main()
