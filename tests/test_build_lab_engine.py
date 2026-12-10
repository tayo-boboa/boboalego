from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.build_lab import (  # noqa: E402
    BuildDraft,
    BuildLabAction,
    BuildLabError,
    BuildLabRequest,
    BuildLabSession,
    BuildPlan,
    ContentRef,
    InventorySnapshot,
    LearnerProfile,
    NullTextAdapter,
    TextPolicy,
    apply_action,
    apply_text_overlay,
    build_save_payload,
    collect_text_fields,
    explain,
    render_child,
    render_coach,
    start_session,
)
from bioglow.build_lab.build_case import composition_for_build  # noqa: E402
from bioglow.build_lab.capabilities import (  # noqa: E402
    BuildIndex,
    BuildProfile,
    Substitution,
    best_build_match,
    build_index,
    capabilities_for_text,
    is_passenger_ride,
    nearest_composition,
    preferred_build_match,
    rank_builds,
    source_build_id,
)
from bioglow.build_lab.content import (  # noqa: E402
    HouseholdRecord,
    default_content_pack,
    household_records,
    inventory_from_availability,
    inventory_from_book2,
    inventory_subset,
)
from bioglow.build_lab.kits import rank_kits, score_kit, select_kit  # noqa: E402
from bioglow.build_lab.rationale import (  # noqa: E402
    rationale_coverage,
    rationale_for_step,
)
from bioglow.build_lab.resolver import (  # noqa: E402
    RequirementSpec,
    ResolveResult,
    resolve,
)
from bioglow.build_lab.types import (  # noqa: E402
    AgeBand,
    Candidate,
    Provenance,
    Question,
    Requirement,
    TextOverlay,
    TextResult,
)

MAZE = "seed-path-maze-a-maze-ing"
STORY = "seed-story-session-8-team-model"


def request(
    *,
    band: AgeBand = "builder",
    session_number: int = 1,
    inventory: InventorySnapshot | None = None,
    prior_draft: BuildDraft | None = None,
) -> BuildLabRequest:
    return BuildLabRequest(
        session_id=f"ses-{session_number}-{band}",
        session_number=session_number,
        purpose="game",
        learner=LearnerProfile(kind="child", age_band=band),
        content=ContentRef("t041-build-lab", "1.0.0"),
        inventory=inventory or inventory_from_availability(),
        prior_draft=prior_draft,
    )


def require_plan(session: BuildLabSession) -> BuildPlan:
    if session.plan is None:
        raise AssertionError("plan was not composed")
    return session.plan


def require_question(session: BuildLabSession) -> Question:
    if session.question is None:
        raise AssertionError("question was not set")
    return session.question


def req_by_part(plan: BuildPlan, part_id: str) -> Requirement:
    return next(item for item in plan.requirements if item.part_id == part_id)


def cand_by_edge(requirement: Requirement, edge_id: str) -> Candidate:
    return next(
        candidate for candidate in requirement.candidates if candidate.edge_id == edge_id
    )


def choose(seed_id: str, band: AgeBand = "builder") -> BuildLabSession:
    session = start_session(request(band=band))
    return apply_action(session, BuildLabAction("choose_suggestion", seed_id=seed_id))


def answer_all(session: BuildLabSession) -> BuildLabSession:
    while session.state == "shaping" and session.question is not None:
        session = apply_action(
            session,
            BuildLabAction(
                "answer_turn", choice_id=require_question(session).choices[0].choice_id
            ),
        )
    return session


class SessionTests(unittest.TestCase):
    def test_start_suggests_three(self) -> None:
        session = start_session(request())
        self.assertEqual(session.state, "suggesting")
        self.assertEqual(len(session.suggestions), 3)
        self.assertEqual(session.turn_total, 4)

    def test_preview_and_ready(self) -> None:
        session = choose(MAZE)
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.turn_index, 1)
        session = apply_action(
            session,
            BuildLabAction(
                "answer_turn", choice_id=require_question(session).choices[0].choice_id
            ),
        )
        self.assertIsNone(session.plan)
        session = apply_action(
            session,
            BuildLabAction(
                "answer_turn", choice_id=require_question(session).choices[0].choice_id
            ),
        )
        self.assertIsNotNone(session.plan)
        session = answer_all(session)
        self.assertEqual(session.state, "ready")
        self.assertIsNotNone(session.plan)

    def test_sprout_three_turns_two_choices(self) -> None:
        session = choose(MAZE, "sprout")
        self.assertEqual(session.turn_total, 3)
        self.assertEqual(len(require_question(session).choices), 2)
        session = answer_all(session)
        self.assertEqual(len(session.choice_path), 3)

    def test_innovator_five_turns_and_open_slot(self) -> None:
        session = choose(MAZE, "innovator")
        self.assertEqual(session.turn_total, 5)
        self.assertTrue(require_question(session).open_slot)
        session = apply_action(
            session,
            BuildLabAction("answer_turn", open_text="a new idea"),
        )
        self.assertEqual(session.choice_path[0], "open:a new idea")

    def test_swap_does_not_advance_and_bumps_version(self) -> None:
        session = choose(MAZE)
        session = answer_all(session)
        self.assertEqual(session.state, "ready")
        turn = session.turn_index
        plan_before = require_plan(session)
        version = plan_before.plan_version
        base = req_by_part(plan_before, "91405")
        swap = cand_by_edge(base, "91405-function_preserving-01")
        session = apply_action(
            session,
            BuildLabAction(
                "swap_material",
                requirement_id=base.requirement_id,
                candidate_id=swap.candidate_id,
            ),
        )
        self.assertEqual(session.turn_index, turn)
        self.assertEqual(require_plan(session).plan_version, version + 1)
        requirement = req_by_part(require_plan(session), "91405")
        self.assertEqual(requirement.chosen_candidate_id, swap.candidate_id)
        self.assertTrue(
            any("two 92438" in candidate.label for candidate in requirement.candidates)
        )
        chosen = next(
            candidate
            for candidate in requirement.candidates
            if candidate.candidate_id == requirement.chosen_candidate_id
        )
        self.assertEqual(chosen.quantity_unit, "sets")
        self.assertEqual(chosen.parts_per_set, 2)
        allocation = next(
            item
            for item in require_plan(session).allocations
            if item.requirement_id == requirement.requirement_id
        )
        self.assertEqual(allocation.unit, "sets")
        self.assertEqual(allocation.allocated, 2)
        self.assertEqual(allocation.contributions[0]["stock_tier"], "main_inventory")
        self.assertEqual(allocation.contributions[0]["quantity"], 2)
        self.assertEqual(allocation.contributions[1]["stock_tier"], "set_45345")
        self.assertEqual(allocation.contributions[1]["quantity"], 2)

    def test_label_only_swap_is_unverified(self) -> None:
        session = answer_all(choose(MAZE))
        base = req_by_part(require_plan(session), "91405")
        swapped = cand_by_edge(base, "91405-representation_only-01")
        session = apply_action(
            session,
            BuildLabAction(
                "swap_material",
                requirement_id=base.requirement_id,
                candidate_id=swapped.candidate_id,
            ),
        )
        requirement = req_by_part(require_plan(session), "91405")
        chosen = next(
            candidate
            for candidate in requirement.candidates
            if candidate.candidate_id == requirement.chosen_candidate_id
        )
        self.assertEqual(chosen.stock_basis, "unverified")
        self.assertIsNone(chosen.quantity_available)
        self.assertEqual(requirement.draw_line, "check your spare parts")
        self.assertIsNone(requirement.missing)

    def test_resume_keeps_the_plan(self) -> None:
        session = answer_all(choose(MAZE))
        resumed = start_session(request(prior_draft=session.draft))
        self.assertEqual(resumed.state, "ready")
        self.assertIsNotNone(resumed.plan)
        assert resumed.plan is not None
        assert session.plan is not None
        self.assertEqual(resumed.plan.plan_id, session.plan.plan_id)
        self.assertEqual(resumed.plan.plan_version, session.plan.plan_version)

    def test_partial_part_is_topped_up_from_a_substitute(self) -> None:
        full = inventory_from_availability()
        tiers = {tier: dict(values) for tier, values in full.tiers.items()}
        tiers["main_inventory"]["91405"] = 1
        tiers["set_45345"].pop("91405", None)
        inventory = InventorySnapshot(
            schema_version=full.schema_version,
            snapshot_id="short-fixture",
            source="fixture",
            tiers=tiers,
        )
        session = start_session(request(inventory=inventory))
        session = apply_action(
            session, BuildLabAction("choose_suggestion", seed_id=MAZE)
        )
        session = answer_all(session)
        plan = require_plan(session)
        requirement = req_by_part(plan, "91405")
        self.assertEqual(requirement.missing, 0)
        self.assertEqual(requirement.chosen_by, "default")
        allocation = next(
            item
            for item in plan.allocations
            if item.requirement_id == requirement.requirement_id
        )
        self.assertEqual(
            [segment.kind for segment in allocation.segments],
            ["part", "substitute"],
        )
        self.assertEqual(allocation.segments[0].allocated, 1)
        self.assertIn("swap", requirement.draw_line)

    def test_revise_truncates_choices(self) -> None:
        session = choose(MAZE)
        session = answer_all(session)
        session = apply_action(session, BuildLabAction("revise_turn", turn_index=2))
        self.assertEqual(len(session.choice_path), 1)
        self.assertEqual(session.turn_index, 2)
        self.assertIsNone(session.plan)

    def test_treehouse_describes_and_builds(self) -> None:
        session = start_session(request(session_number=4))
        session = apply_action(
            session,
            BuildLabAction(
                "describe_game",
                text="I need a game to build my own treehouse",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-treehouse-session-4")
        self.assertEqual(session.draft.pattern_id, "balance_tower")
        self.assertIn("treehouse", require_question(session).prompt.lower())
        session = answer_all(session)
        plan = require_plan(session)
        self.assertEqual(plan.title, "Treehouse Camp")
        self.assertEqual(plan.activity_pattern_id, "balance_tower")
        self.assertEqual(plan.evidence_tier, "lesson_backed")
        self.assertEqual(len(plan.requirements), 4)
        self.assertEqual(len(plan.steps), 5)
        self.assertIsNotNone(plan.steps[0].placement)
        self.assertEqual(render_child(plan, "builder").summary.title.text, "Treehouse Camp")

    def test_spin_ball_is_relay_race(self) -> None:
        session = start_session(request(session_number=5))
        session = apply_action(
            session,
            BuildLabAction(
                "describe_game",
                text="I need a game to spin the ball around",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-spin-ball-session-5")
        self.assertEqual(session.draft.pattern_id, "relay_race")
        self.assertIn("starting", require_question(session).prompt.lower())
        session = answer_all(session)
        plan = require_plan(session)
        self.assertEqual(plan.title, "Spin the Ball")
        self.assertEqual(plan.activity_pattern_id, "relay_race")
        self.assertEqual(len(plan.requirements), 13)
        self.assertEqual(len(plan.steps), 11)
        self.assertIn("Spin the platform", plan.steps[-1].instruction)

    def test_relay_and_ride_words_reach_spin_the_ball(self) -> None:
        for text in (
            "relay race",
            "a game that will check pass and give a ride",
            "a merry-go-round ride",
        ):
            with self.subTest(text=text):
                session = apply_action(
                    start_session(request(session_number=5)),
                    BuildLabAction("describe_game", text=text),
                )
                self.assertEqual(session.state, "shaping")
                self.assertEqual(session.draft.seed_id, "seed-spin-ball-session-5")
                self.assertEqual(session.draft.pattern_id, "relay_race")
                assert session.describe is not None
                self.assertEqual(session.describe["status"], "matched")

    def test_rescue_lift_is_balance_tower(self) -> None:
        session = start_session(request(session_number=5))
        session = apply_action(
            session,
            BuildLabAction(
                "describe_game",
                text="I need game to lift broken cars or objects",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-rescue-lift-session-5")
        self.assertEqual(session.draft.pattern_id, "balance_tower")
        self.assertIn("rescue", require_question(session).prompt.lower())
        session = answer_all(session)
        plan = require_plan(session)
        self.assertEqual(plan.title, "Rescue Lift")
        self.assertEqual(plan.activity_pattern_id, "balance_tower")
        self.assertEqual(plan.evidence_tier, "build_backed")
        self.assertEqual(len(plan.requirements), 19)
        self.assertEqual(len(plan.steps), 12)
        self.assertIn("hold it for three seconds", plan.steps[-1].instruction)
        load = next(item for item in plan.requirements if item.role == "load")
        self.assertEqual(load.missing, 0)
        self.assertEqual(load.chosen_by, "default")
        self.assertIn("Toy car", [candidate.label for candidate in load.candidates])
        chosen = next(
            candidate
            for candidate in load.candidates
            if candidate.candidate_id == load.chosen_candidate_id
        )
        self.assertEqual(chosen.kind, "recipe")
        allocation = next(
            item
            for item in plan.allocations
            if item.requirement_id == load.requirement_id
        )
        self.assertEqual(allocation.segments[0].kind, "recipe")
        self.assertEqual(allocation.segments[0].allocated, load.quantity)

    def test_lift_words_beat_the_generic_lift_synonym(self) -> None:
        for text in ("lift objects", "rescue lift", "lift a heavy box"):
            with self.subTest(text=text):
                session = apply_action(
                    start_session(request(session_number=5)),
                    BuildLabAction("describe_game", text=text),
                )
                self.assertEqual(session.state, "shaping")
                self.assertEqual(
                    session.draft.seed_id, "seed-rescue-lift-session-5"
                )

        bare = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction("describe_game", text="lift"),
        )
        self.assertEqual(bare.state, "coach_needed")
        assert bare.describe is not None
        self.assertEqual(bare.describe["status"], "ambiguous")

    def test_penalty_path_is_target_aim(self) -> None:
        session = start_session(request(session_number=5))
        session = apply_action(
            session,
            BuildLabAction(
                "describe_game",
                text="I want a game where I can kick the ball round a path to hole",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-target-path-penalty")
        self.assertEqual(session.draft.pattern_id, "target_aim")
        self.assertIn("hole", require_question(session).prompt.lower())
        session = answer_all(session)
        plan = require_plan(session)
        self.assertEqual(plan.title, "Penalty Path")
        self.assertEqual(plan.activity_pattern_id, "target_aim")
        self.assertEqual(len(plan.requirements), 9)
        self.assertEqual(len(plan.steps), 9)
        self.assertIn("Kick the ball", plan.steps[-1].instruction)
        self.assertIn("hole", plan.steps[-1].verification.lower())

    def test_crane_with_lever_describes_and_builds(self) -> None:
        session = start_session(request(session_number=5))
        session = apply_action(
            session,
            BuildLabAction(
                "describe_game",
                text="I need to build a crane with a lever game",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-crane-lever-session-5")
        self.assertEqual(session.draft.pattern_id, "target_aim")
        self.assertIn("target", require_question(session).prompt.lower())
        session = answer_all(session)
        plan = require_plan(session)
        self.assertEqual(plan.title, "Crane Lever")
        self.assertEqual(plan.activity_pattern_id, "target_aim")
        self.assertEqual(plan.evidence_tier, "build_backed")
        self.assertGreaterEqual(len(plan.requirements), 14)
        self.assertEqual(len(plan.steps), 11)
        self.assertIn(2, plan.steps[0].source_pages)
        arm = next(
            item for item in plan.requirements if item.part_id == "3703"
        )
        self.assertIn("set_45401", arm.draw_line)
        self.assertEqual(render_child(plan, "builder").summary.title.text, "Crane Lever")

    def test_free_text_matched_ambiguous_novel(self) -> None:
        matched = apply_action(
            start_session(request()),
            BuildLabAction("describe_game", text="a rainforest maze"),
        )
        self.assertEqual(matched.state, "shaping")
        self.assertEqual(matched.draft.seed_id, MAZE)

        ambiguous = apply_action(
            start_session(request()),
            BuildLabAction("describe_game", text="maze story"),
        )
        self.assertEqual(ambiguous.state, "coach_needed")
        assert ambiguous.describe is not None
        self.assertEqual(ambiguous.describe["status"], "ambiguous")
        self.assertIn(
            "Rainforest Rescue Maze", str(ambiguous.describe["coach_question"])
        )
        self.assertGreaterEqual(len(ambiguous.describe["matches"]), 2)

        novel = apply_action(
            start_session(request()),
            BuildLabAction("describe_game", text="a volcano game"),
        )
        self.assertEqual(novel.state, "shaping")
        self.assertIsNotNone(novel.describe)
        assert novel.describe is not None
        self.assertEqual(novel.describe["status"], "novel")
        self.assertEqual(novel.extend_text, "a volcano game")
        self.assertNotIn("nearest_build_id", novel.describe)
        self.assertEqual(novel.draft.seed_id, MAZE)


class PlanViewTests(unittest.TestCase):
    session: BuildLabSession
    plan: BuildPlan

    @classmethod
    def setUpClass(cls) -> None:
        cls.session = answer_all(choose(MAZE))
        if cls.session.plan is None:
            raise AssertionError("plan was not composed")
        cls.plan = cls.session.plan

    def test_tier_draw_and_provenance_classes(self) -> None:
        wall = req_by_part(self.plan, "3702")
        side = req_by_part(self.plan, "3703")
        token = req_by_part(self.plan, "54821")
        self.assertIn("set_45345", wall.draw_line)
        self.assertIn("set_45401", side.draw_line)
        chosen_token = next(
            candidate
            for candidate in token.candidates
            if candidate.candidate_id == token.chosen_candidate_id
        )
        self.assertEqual(chosen_token.kind, "part")
        self.assertTrue(any(candidate.kind == "recipe" for candidate in token.candidates))
        classes = {
            provenance.klass
            for requirement in self.plan.requirements
            for candidate in requirement.candidates
            for provenance in candidate.provenance
        }
        self.assertIn("source_step", classes)
        self.assertIn("substitution", classes)
        self.assertIn("household_recipe", classes)

    def test_child_and_coach_views_are_separate(self) -> None:
        child = render_child(self.plan, "builder")
        coach = render_coach(self.plan, self.session.draft)
        self.assertEqual(len(child.requirements), len(self.plan.requirements))
        self.assertFalse(hasattr(child.requirements[0], "provenance"))
        self.assertTrue(any(item.allocation is not None for item in coach.requirements))
        self.assertFalse(hasattr(coach, "confirm_swap"))

    def test_child_view_carries_every_step_for_every_band(self) -> None:
        sprout = render_child(self.plan, "sprout")
        builder = render_child(self.plan, "builder")
        innovator = render_child(self.plan, "innovator")
        total = len(self.plan.steps)
        for view in (sprout, builder, innovator):
            self.assertEqual(len(view.steps), total)
            self.assertEqual(view.step_window.shown, total)
            self.assertEqual(view.step_window.total, total)
        self.assertTrue(sprout.audio_default_on)
        self.assertFalse(builder.audio_default_on)

    def test_session_8_is_slide_backed_with_no_build(self) -> None:
        session = answer_all(choose(STORY))
        plan = require_plan(session)
        self.assertEqual(plan.evidence_tier, "slide_backed")
        self.assertEqual(plan.requirements, ())
        self.assertEqual(plan.steps, ())
        self.assertEqual(len(plan.prompts), 1)
        page_locator = plan.prompts[0].text.provenance[1].locator
        self.assertEqual(page_locator["page"], 22)
        self.assertEqual(page_locator["page_span"], [22, 24])

    def test_explain_child_and_coach(self) -> None:
        step_id = self.plan.steps[0].step_id
        child = explain(self.plan, step_id, "child")
        coach = explain(self.plan, step_id, "coach")
        self.assertIsNone(child.locator)
        self.assertIsNone(child.badge)
        self.assertIsNotNone(coach.locator)
        self.assertEqual(coach.badge, "Reviewed")

    def test_save_payload(self) -> None:
        payload = build_save_payload(self.session)
        self.assertEqual(payload.summary.plan_id, self.plan.plan_id)
        self.assertEqual(payload.summary.step_count, len(self.plan.steps))
        with self.assertRaises(BuildLabError):
            build_save_payload(choose(MAZE))

    def test_text_generation_is_off_by_default(self) -> None:
        child = render_child(self.plan, "builder")
        self.assertIsNone(collect_text_fields(child, TextPolicy()))
        request_model = collect_text_fields(child, TextPolicy(enabled=True))
        assert request_model is not None
        with self.assertRaises(RuntimeError):
            NullTextAdapter().adapt(request_model)

    def test_text_overlay_accepts_a_title_and_rejects_an_unknown_field(self) -> None:
        child = render_child(self.plan, "builder")
        request_model = collect_text_fields(child, TextPolicy(enabled=True))
        self.assertIsNotNone(request_model)
        assert request_model is not None
        result = TextResult(
            status="ok",
            overlay={"title": TextOverlay("Rainforest Maze", "Rainforest Maze")},
            usage=None,
            fallback_reason=None,
        )
        adapted = apply_text_overlay(child, result)
        self.assertEqual(adapted.summary.title.text, "Rainforest Maze")
        invalid = TextResult(
            status="ok",
            overlay={"nope": TextOverlay("Bad", "Bad")},
            usage=None,
            fallback_reason=None,
        )
        self.assertEqual(
            apply_text_overlay(child, invalid).summary.title.text,
            child.summary.title.text,
        )


class CompositionTests(unittest.TestCase):
    def test_penalty_path_is_composed_from_pattern_kit_theme_twist(self) -> None:
        pack = default_content_pack()
        self.assertFalse(
            any(seed.seed_id == "seed-target-path-penalty" for seed in pack.seeds)
        )
        composition = next(
            item
            for item in pack.compositions
            if item.composition_id == "seed-target-path-penalty"
        )
        self.assertEqual(composition.pattern_id, "target_aim")
        self.assertIsNone(composition.kit_id)
        self.assertEqual(
            select_kit(composition.pattern_id, composition.theme_id),
            "a-maze-ing",
        )
        self.assertEqual(composition.theme_id, "penalty")
        self.assertEqual(composition.twist_id, "ball_to_hole")
        seed = pack.seed("seed-target-path-penalty")
        self.assertEqual(seed.title, "Penalty Path")
        self.assertEqual(seed.pattern_id, "target_aim")

        self.assertFalse(
            any(seed.seed_id == "seed-crane-lever-session-5" for seed in pack.seeds)
        )
        crane = next(
            item
            for item in pack.compositions
            if item.composition_id == "seed-crane-lever-session-5"
        )
        self.assertEqual(crane.pattern_id, "target_aim")
        self.assertIsNone(crane.kit_id)
        self.assertEqual(select_kit(crane.pattern_id, crane.theme_id), "levers")
        self.assertEqual(crane.theme_id, "crane")
        self.assertEqual(crane.twist_id, "lever_lift")
        self.assertEqual(pack.seed("seed-crane-lever-session-5").title, "Crane Lever")


class CorpusIndexTests(unittest.TestCase):
    def test_index_covers_every_authored_build(self) -> None:
        index = build_index()
        build_ids = {profile.build_id for profile in index.builds}
        self.assertEqual(len(build_ids), 42)
        self.assertIn("weightlifter", build_ids)
        self.assertIn("a-maze-ing", build_ids)
        self.assertIn("spinning-ferris-wheel", build_ids)
        weightlifter = next(
            profile
            for profile in index.builds
            if profile.build_id == "weightlifter"
        )
        self.assertIn("lift", weightlifter.capabilities)
        self.assertTrue(weightlifter.required_parts)

    def test_capabilities_come_from_functions_not_game_names(self) -> None:
        self.assertLessEqual(
            {"pass", "ride"},
            capabilities_for_text("a game that will check pass and give a ride"),
        )
        self.assertIn(
            "lift",
            capabilities_for_text("a game about a weightlifter"),
        )
        self.assertLessEqual(
            {"ride", "spin"},
            capabilities_for_text("a game about a ferris wheel"),
        )

    def test_capabilities_use_everyday_grade_school_phrasing(self) -> None:
        cases = {
            "scoop up the blocks": "lift",
            "grab the block with a claw": "hold",
            "find the way out of a maze": "route",
            "spin the turntable": "spin",
            "ride the school bus": "ride",
            "roll down the ramp": "roll",
            "throw at the target": "aim",
            "catapult a ball": "launch",
            "pass the baton in a relay": "pass",
            "build a strong bridge": "support",
            "turn the gears": "gear",
            "pull the rope over a pulley": "pulley",
            "a light sensor alarm": "sense",
        }
        for text, capability in cases.items():
            with self.subTest(text=text):
                self.assertIn(capability, capabilities_for_text(text))

    def test_passenger_pickup_adds_ride_evidence(self) -> None:
        school_run = capabilities_for_text(
            "I need a game to pick up kids from school"
        )
        self.assertIn("ride", school_run)
        # The lift/hold reading stays available as component evidence for the
        # reasoning agent; it is not overwritten by the passenger reading.
        self.assertLessEqual({"hold", "lift"}, school_run)
        # A non-passenger object keeps its existing lift-only reading.
        self.assertLessEqual(
            {"hold", "lift"}, capabilities_for_text("pick up trash")
        )
        self.assertNotIn("ride", capabilities_for_text("pick up trash"))
        self.assertNotIn(
            "ride",
            capabilities_for_text("pick up dead animals for disposal"),
        )
        # Children often write the verb as one word.
        joined = capabilities_for_text("I game to pickup my friends")
        self.assertIn("ride", joined)
        self.assertLessEqual({"hold", "lift"}, joined)

    def test_passenger_ride_is_not_an_amusement_ride(self) -> None:
        self.assertTrue(
            is_passenger_ride("give my friend a ride to school")
        )
        self.assertTrue(is_passenger_ride("give my friend a ride"))
        self.assertFalse(
            is_passenger_ride("give my friend a ride on a carousel")
        )

    def test_rank_builds_prefers_the_matching_corpus_build(self) -> None:
        inventory = inventory_from_availability()
        cases = {
            "a game about a weightlifter": "weightlifter",
            "a game about a maze": "a-maze-ing",
            "a game about a ferris wheel": "spinning-ferris-wheel",
            "a game about a carousel": "classic-carousel",
            "make a bridge for goats": "treehouse-camp-session-4",
        }
        for text, build_id in cases.items():
            with self.subTest(text=text):
                ranked = rank_builds(text, inventory=inventory)
                self.assertEqual(ranked[0].build_id, build_id)
                self.assertGreater(ranked[0].score, 0.0)

    def test_ride_and_spin_queries_rank_a_functional_match(self) -> None:
        inventory = inventory_from_availability()
        ride = rank_builds(
            "a game that will check pass and give a ride",
            inventory=inventory,
        )[0]
        self.assertIn("ride", ride.matched_capabilities)
        spin = rank_builds("a game about a turntable", inventory=inventory)[0]
        self.assertIn("spin", spin.matched_capabilities)

    def test_source_builds_are_declared(self) -> None:
        pack = default_content_pack()
        expected = {
            "seed-spin-ball-session-5": "merry-go-round",
            "seed-rescue-lift-session-5": "weightlifter",
            "seed-treehouse-session-4": "treehouse-camp-session-4",
            "seed-path-maze-a-maze-ing": "a-maze-ing",
            "seed-target-path-penalty": "a-maze-ing",
            "seed-crane-lever-session-5": "levers",
            "seed-story-session-8-team-model": None,
        }
        for composition in pack.compositions:
            with self.subTest(composition=composition.composition_id):
                self.assertEqual(
                    source_build_id(composition),
                    expected[composition.composition_id],
                )

    def test_build_case_comes_from_the_source_guide(self) -> None:
        composition = composition_for_build("classic-carousel", 5)
        self.assertIsNotNone(composition)
        assert composition is not None
        self.assertEqual(composition.title, "Classic Carousel")
        self.assertEqual(composition.pattern_id, "build_case")
        self.assertEqual(composition.page_numbers, tuple(range(1, 13)))
        self.assertEqual(composition.source_build_ids, ("classic-carousel",))
        self.assertTrue(composition.include_build_parts)

    def test_named_build_gets_its_own_case(self) -> None:
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction(
                "describe_game",
                text="a game about a carousel",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-build-classic-carousel")
        self.assertEqual(session.draft.pattern_id, "build_case")
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "matched")
        self.assertEqual(
            session.describe["nearest_build_id"], "classic-carousel"
        )
        plan = require_plan(answer_all(session))
        self.assertEqual(plan.title, "Classic Carousel")
        self.assertEqual(plan.activity_pattern_id, "build_case")
        self.assertEqual(plan.evidence_tier, "build_backed")
        self.assertEqual(len(plan.steps), 13)
        self.assertGreaterEqual(len(plan.requirements), 25)
        self.assertGreaterEqual(
            sum(1 for item in plan.requirements if item.missing == 0),
            25,
        )
        self.assertIn("Classic Carousel", plan.summary.text)
        self.assertIn("carousel", plan.steps[-1].instruction.lower())
        self.assertTrue(any(item.role == "drive" for item in plan.requirements))
        child = render_child(plan, "builder")
        self.assertEqual(child.summary.title.text, "Classic Carousel")
        self.assertTrue(child.requirements)
        self.assertTrue(render_coach(plan).requirements)

    def test_auto_build_case_resumes(self) -> None:
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction(
                "describe_game",
                text="a game about a classic carousel",
            ),
        )
        session = apply_action(
            session,
            BuildLabAction(
                "answer_turn",
                choice_id=require_question(session).choices[0].choice_id,
            ),
        )
        resumed = start_session(
            request(session_number=5, prior_draft=session.draft)
        )
        self.assertEqual(
            resumed.draft.seed_id, "seed-build-classic-carousel"
        )
        self.assertIsNotNone(resumed.question)
        plan = require_plan(answer_all(resumed))
        self.assertEqual(plan.title, "Classic Carousel")

    def test_named_build_with_short_parts_falls_back(self) -> None:
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction(
                "describe_game",
                text="a game about a car launcher",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-build-race-car")
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "matched")
        self.assertEqual(session.describe["nearest_build_id"], "race-car")
        self.assertEqual(session.extend_text, "a game about a car launcher")
        plan = require_plan(answer_all(session))
        self.assertEqual(plan.title, "Race Car")

    def test_bioglow_tree_plays_from_the_default_inventory(self) -> None:
        # The default club inventory folds the BIOGLOW set in, so the tree is
        # playable without the caller supplying the Book 2 snapshot.
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction(
                "describe_game",
                text="a game about the bioglow tree",
            ),
        )
        self.assertEqual(
            session.draft.seed_id, "seed-build-bioglow-book-1"
        )
        plan = require_plan(answer_all(session))
        self.assertIn("BIOGLOW", plan.title)
        self.assertTrue(all(r.missing == 0 for r in plan.requirements))
        self.assertEqual(
            plan.inventory_snapshot["unreviewed_tiers"], ""
        )
        self.assertTrue(
            any(
                contribution["stock_tier"] == "set_45833"
                for allocation in plan.allocations
                for contribution in allocation.contributions
            )
        )

    def test_bioglow_tree_plays_from_the_book2_inventory(self) -> None:
        session = apply_action(
            start_session(request(session_number=5, inventory=inventory_from_book2())),
            BuildLabAction(
                "describe_game",
                text="a game about the bioglow tree",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-build-bioglow-book-1")
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "matched")
        self.assertEqual(
            session.describe["nearest_build_availability"], 1.0
        )
        plan = require_plan(answer_all(session))
        self.assertIn("BIOGLOW", plan.title)
        self.assertGreaterEqual(len(plan.requirements), 50)
        self.assertTrue(all(r.missing == 0 for r in plan.requirements))

    def test_provisional_parts_make_animal_alarm_composable(self) -> None:
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction(
                "describe_game",
                text="a game about an animal alarm",
            ),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(
            session.draft.seed_id, "seed-build-animal-alarm-session-3"
        )
        assert session.describe is not None
        self.assertEqual(
            session.describe["nearest_build_id"], "animal-alarm-session-3"
        )
        plan = require_plan(answer_all(session))
        self.assertIn("Animal Alarm", plan.title)
        self.assertGreater(len(plan.requirements), 0)
        self.assertEqual(
            session.describe["nearest_build_availability"], 1.0
        )

    def test_named_build_with_no_available_parts_uses_generic_frame(self) -> None:
        text = "a game about a classic carousel"
        session = apply_action(
            start_session(
                request(
                    session_number=5,
                    inventory=inventory_subset(()),
                )
            ),
            BuildLabAction("describe_game", text=text),
        )
        self.assertEqual(session.draft.seed_id, MAZE)
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "novel")
        self.assertEqual(
            session.describe["nearest_build_id"], "classic-carousel"
        )
        self.assertEqual(session.describe["nearest_build_availability"], 0.0)
        self.assertEqual(session.extend_text, text)

    def test_availability_floor_skips_an_incomplete_named_build(self) -> None:
        inventory = inventory_from_availability()
        match = best_build_match(
            "a game about a flashing snail", inventory=inventory
        )
        self.assertIsNotNone(match)
        assert match is not None
        self.assertNotEqual(match.build_id, "flashing-snail")
        self.assertGreaterEqual(match.availability, 0.5)
        preferred = preferred_build_match(
            "a game about a car launcher", inventory=inventory
        )
        self.assertIsNotNone(preferred)
        assert preferred is not None
        self.assertEqual(preferred.build_id, "race-car")

    def test_tree_words_fall_back_to_treehouse(self) -> None:
        text = "game to decorate christmas tree"
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction("describe_game", text=text),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(session.draft.seed_id, "seed-treehouse-session-4")
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "novel")
        self.assertEqual(
            session.describe["nearest_build_id"],
            "treehouse-camp-session-4",
        )
        self.assertEqual(session.extend_text, text)
        plan = require_plan(answer_all(session))
        self.assertEqual(plan.title, "Treehouse Camp")

    def test_around_does_not_hijack_trash_pickup(self) -> None:
        for text in (
            "games going arround the kitchen picking up trash",
            "a game going around the kitchen picking up trash",
        ):
            with self.subTest(text=text):
                session = apply_action(
                    start_session(request(session_number=5)),
                    BuildLabAction("describe_game", text=text),
                )
                self.assertEqual(session.state, "shaping")
                self.assertEqual(
                    session.draft.seed_id,
                    "seed-build-trash-monster-machine",
                )
                plan = require_plan(answer_all(session))
                self.assertEqual(plan.title, "Trash Monster Machine")
                self.assertTrue(
                    all(item.missing == 0 for item in plan.requirements)
                )
                self.assertEqual(session.extend_text, text)

    def test_pass_word_does_not_hijack_the_spinning_table(self) -> None:
        text = (
            "a game with spinning serving table that stop with customer "
            "pass for food"
        )
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction("describe_game", text=text),
        )
        self.assertEqual(session.state, "shaping")
        self.assertEqual(
            session.draft.seed_id, "seed-build-spinning-ferris-wheel"
        )
        assert session.describe is not None
        self.assertEqual(session.describe["status"], "novel")
        self.assertEqual(
            session.describe["nearest_build_id"], "spinning-ferris-wheel"
        )
        self.assertEqual(session.extend_text, text)
        plan = require_plan(answer_all(session))
        self.assertEqual(plan.title, "The Spinning Ferris Wheel")
        self.assertIn("Spinning Ferris Wheel", plan.summary.text)
        self.assertNotIn("the The", plan.summary.text)

    def test_spot_who_comes_through_finds_motion_detector(self) -> None:
        for text in (
            "game to spot who come through",
            "a game to detect who comes through",
            "a game that spots someone coming through",
            "a motion detector game",
        ):
            with self.subTest(text=text):
                session = apply_action(
                    start_session(request(session_number=5)),
                    BuildLabAction("describe_game", text=text),
                )
                self.assertEqual(session.state, "shaping")
                self.assertEqual(
                    session.draft.seed_id, "seed-build-detecting-motion"
                )
                assert session.describe is not None
                self.assertEqual(
                    session.describe["nearest_build_id"], "detecting-motion"
                )
                plan = require_plan(answer_all(session))
                self.assertEqual(plan.title, "Detecting Motion")

    def test_spot_the_difference_does_not_claim_the_detector(self) -> None:
        session = apply_action(
            start_session(request(session_number=5)),
            BuildLabAction(
                "describe_game",
                text="a game to spot the difference",
            ),
        )
        self.assertNotEqual(
            session.draft.seed_id, "seed-build-detecting-motion"
        )
        assert session.describe is not None
        self.assertNotEqual(
            session.describe.get("nearest_build_id"), "detecting-motion"
        )

    def test_corpus_fallback_routes_to_the_nearest_build(self) -> None:
        cases = {
            "a game about a weightlifter": (
                "seed-rescue-lift-session-5",
                "Rescue Lift",
                "novel",
                True,
            ),
            "a game about a ferris wheel": (
                "seed-build-spinning-ferris-wheel",
                "The Spinning Ferris Wheel",
                "matched",
                False,
            ),
            "a game where you find your way through walls": (
                "seed-path-maze-a-maze-ing",
                "Rainforest Rescue Maze",
                "novel",
                True,
            ),
            "a game about a turntable": (
                "seed-build-twirling-teacups",
                "Twirling Teacups",
                "novel",
                True,
            ),
            "make a bridge for goats": (
                "seed-treehouse-session-4",
                "Treehouse Camp",
                "novel",
                True,
            ),
        }
        for text, (seed_id, title, status, keeps_text) in cases.items():
            with self.subTest(text=text):
                session = apply_action(
                    start_session(request(session_number=5)),
                    BuildLabAction("describe_game", text=text),
                )
                self.assertEqual(session.state, "shaping")
                self.assertEqual(session.draft.seed_id, seed_id)
                assert session.describe is not None
                self.assertEqual(session.describe["status"], status)
                self.assertIsNotNone(session.describe["nearest_build_id"])
                if keeps_text:
                    self.assertEqual(session.extend_text, text)
                else:
                    self.assertIsNone(session.extend_text)
                plan = require_plan(answer_all(session))
                self.assertEqual(plan.title, title)

    def test_nearest_composition_returns_the_build_match(self) -> None:
        pack = default_content_pack()
        composition, match = nearest_composition(
            "a game about a weightlifter",
            pack,
            inventory_from_availability(),
        )
        self.assertIsNotNone(composition)
        assert composition is not None
        self.assertEqual(composition.composition_id, "seed-rescue-lift-session-5")
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match.build_id, "weightlifter")


class SubstituteAvailabilityTests(unittest.TestCase):
    def _index(self) -> BuildIndex:
        profile = BuildProfile(
            build_id="probe",
            title="Probe Lift",
            capabilities=frozenset({"lift"}),
            required_parts=(("3001", 2),),
            title_tokens=frozenset({"probe", "lift"}),
            body_tokens=frozenset(),
            alias_phrases=(),
        )
        return BuildIndex(
            builds=(profile,),
            idf={},
            substitutions={
                "3001": (Substitution("3003", 2, "function_preserving"),)
            },
        )

    def _snapshot(self, quantity: int) -> InventorySnapshot:
        return InventorySnapshot(
            schema_version="1.0",
            snapshot_id="probe-book2",
            source="fixture",
            tiers={"main_inventory": {}, "set_45833": {"3003": quantity}},
            unreviewed_tiers=("set_45833",),
        )

    def test_book2_substitute_is_counted_in_whole_sets(self) -> None:
        match = rank_builds(
            "lift", inventory=self._snapshot(4), index=self._index()
        )[0]
        self.assertEqual(match.availability, 1.0)
        self.assertEqual(match.missing_parts, ())

    def test_substitute_stock_below_the_sets_needed_stays_missing(self) -> None:
        match = rank_builds(
            "lift", inventory=self._snapshot(2), index=self._index()
        )[0]
        self.assertEqual(match.availability, 0.0)
        self.assertEqual(match.missing_parts, ("3001",))


class ResolverTopUpTests(unittest.TestCase):
    def _provenance(self, reviewed: bool = True) -> tuple[Provenance, ...]:
        return (
            Provenance(
                klass="source_step",
                source_kind="build_guide",
                locator={},
                review_state="reviewed" if reviewed else "needs_review",
                approval_state="approved" if reviewed else "pending",
                rights_status="provided",
                badge="Reviewed",
                evidence_tier="build_backed",
            ),
        )

    def _spec(
        self, *, quantity: int = 2, role: str = "part", reviewed: bool = True
    ) -> RequirementSpec:
        return RequirementSpec(
            requirement_id="req-x",
            role=role,
            part_id="3001",
            part_name="Brick 2 x 4",
            label="2× green 2 x 4",
            quantity=quantity,
            color="green",
            color_critical=False,
            footprint=None,
            confidence_band="A",
            provenance=self._provenance(reviewed),
        )

    def _edge(
        self,
        edge_id: str,
        to_part_id: str,
        *,
        relation: str = "function_preserving",
        to_quantity: int = 1,
    ) -> dict[str, object]:
        return {
            "edge_id": edge_id,
            "from_part_id": "3001",
            "to_part_id": to_part_id,
            "to_label": to_part_id,
            "to_quantity": to_quantity,
            "relation": relation,
            "review_state": "reviewed",
            "approval_state": "approved",
            "rights_status": "provided",
            "confidence": "B",
        }

    def _resolve(
        self,
        inventory: InventorySnapshot,
        *,
        edges: tuple[dict[str, object], ...] = (),
        household: tuple[HouseholdRecord, ...] = (),
        role: str = "part",
        reviewed: bool = True,
    ) -> ResolveResult:
        return resolve(
            [self._spec(role=role, reviewed=reviewed)],
            inventory,
            LearnerProfile(kind="child", age_band="builder"),
            {},
            edges,
            {},
            household,
        )

    def test_book2_substitute_is_tried_before_a_club_substitute(self) -> None:
        inventory = InventorySnapshot(
            schema_version="1.0",
            snapshot_id="probe",
            source="fixture",
            tiers={
                "main_inventory": {"3002": 2},
                "set_45833": {"3003": 2},
            },
        )
        result = self._resolve(
            inventory,
            edges=(
                self._edge("e-club", "3002"),
                self._edge(
                    "e-book2",
                    "3003",
                    relation="function_approximating",
                ),
            ),
        )
        requirement = result.requirements[0]
        self.assertEqual(requirement.missing, 0)
        self.assertIn("e-book2", requirement.chosen_candidate_id or "")

    def test_partial_direct_stock_is_topped_up_from_book2(self) -> None:
        inventory = InventorySnapshot(
            schema_version="1.0",
            snapshot_id="probe",
            source="fixture",
            tiers={
                "main_inventory": {"3001": 1},
                "set_45833": {"3003": 3},
            },
        )
        result = self._resolve(
            inventory, edges=(self._edge("e-book2", "3003"),)
        )
        requirement = result.requirements[0]
        allocation = result.allocations[0]
        self.assertEqual(requirement.missing, 0)
        self.assertEqual(
            [segment.kind for segment in allocation.segments],
            ["part", "substitute"],
        )
        self.assertEqual(allocation.segments[0].allocated, 1)
        self.assertEqual(allocation.segments[1].allocated, 1)
        self.assertEqual(requirement.draw_line, "1 available + 1 swap")

    def test_household_follows_substitutes(self) -> None:
        inventory = InventorySnapshot(
            schema_version="1.0",
            snapshot_id="probe",
            source="fixture",
            tiers={},
        )
        result = self._resolve(
            inventory, household=household_records(), role="token"
        )
        requirement = result.requirements[0]
        self.assertEqual(requirement.missing, 0)
        chosen = next(
            candidate
            for candidate in requirement.candidates
            if candidate.candidate_id == requirement.chosen_candidate_id
        )
        self.assertEqual(chosen.kind, "recipe")
        self.assertEqual(result.allocations[0].segments[0].kind, "recipe")

    def test_coach_is_the_last_resort(self) -> None:
        inventory = InventorySnapshot(
            schema_version="1.0",
            snapshot_id="probe",
            source="fixture",
            tiers={},
        )
        result = self._resolve(inventory, reviewed=False)
        requirement = result.requirements[0]
        self.assertIsNone(requirement.chosen_candidate_id)
        self.assertEqual(requirement.missing, 2)
        self.assertEqual(requirement.draw_line, "Ask your coach.")
        self.assertEqual(result.resolutions[0].reason_code, "no_match")

    def test_shortage_remains_when_no_fallback_covers_it(self) -> None:
        inventory = InventorySnapshot(
            schema_version="1.0",
            snapshot_id="probe",
            source="fixture",
            tiers={"main_inventory": {"3001": 1}},
        )
        result = self._resolve(
            inventory, edges=(self._edge("e-empty", "3003"),)
        )
        requirement = result.requirements[0]
        self.assertEqual(requirement.missing, 1)
        self.assertEqual(requirement.chosen_candidate_id, "cand-req-x-direct")
        self.assertIn("ask your coach", requirement.draw_line)
        self.assertNotIn("use a swap", requirement.draw_line)

    def test_shortage_after_a_partial_swap_points_to_another_swap(self) -> None:
        inventory = InventorySnapshot(
            schema_version="1.0",
            snapshot_id="probe",
            source="fixture",
            tiers={"set_45833": {"3003": 1}},
        )
        result = self._resolve(
            inventory, edges=(self._edge("e-book2", "3003"),)
        )
        requirement = result.requirements[0]
        self.assertEqual(requirement.missing, 1)
        self.assertIn("another swap", requirement.draw_line)


class KitCoverageTests(unittest.TestCase):
    def test_target_aim_roles_score_kits(self) -> None:
        maze = score_kit("a-maze-ing", "target_aim")
        levers = score_kit("levers", "target_aim")
        content = score_kit("content-pack", "target_aim")
        self.assertEqual(maze.coverage, 0.75)
        self.assertEqual(maze.missing, ("launcher",))
        self.assertEqual(levers.coverage, 0.5)
        self.assertEqual(levers.missing, ("target", "backstop"))
        self.assertEqual(content.coverage, 1.0)
        self.assertEqual(
            [item.kit_id for item in rank_kits("target_aim", ("levers", "a-maze-ing"))],
            ["a-maze-ing", "levers"],
        )


class RationaleTests(unittest.TestCase):
    def test_source_stated_rationale_is_quoted(self) -> None:
        rationale = rationale_for_step(
            "build-text-2#p013-step05.1.2-lift-research-device"
        )
        self.assertIsNotNone(rationale)
        assert rationale is not None
        self.assertEqual(rationale.rationale_status, "source_stated")
        self.assertEqual(rationale.provenance.badge, "Source-stated")
        self.assertIn("attachment point", rationale.rationale_text.lower())
        self.assertEqual(rationale.provenance.locator["pdf_page"], 13)

    def test_no_rationale_step_is_absent(self) -> None:
        self.assertIsNone(
            rationale_for_step("build-text-2#p012-step01.1-lift-research-device")
        )
        coverage = rationale_coverage()
        self.assertEqual(coverage["sub_build_steps"], 41)
        self.assertEqual(coverage["occurrences"], 12)
        self.assertEqual(coverage["rationales"], 10)
        self.assertEqual(coverage["absent"], 2)
        self.assertFalse(coverage["complete_bom"])


class InvalidActionTests(unittest.TestCase):
    def test_answer_before_choose(self) -> None:
        session = start_session(request())
        with self.assertRaises(BuildLabError):
            apply_action(session, BuildLabAction("answer_turn", choice_id="x"))

    def test_swap_before_preview(self) -> None:
        session = choose(MAZE)
        with self.assertRaises(BuildLabError):
            apply_action(
                session,
                BuildLabAction(
                    "swap_material",
                    requirement_id="req-base",
                    candidate_id="cand-req-base-direct",
                ),
            )


if __name__ == "__main__":
    unittest.main()
