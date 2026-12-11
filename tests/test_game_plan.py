"""Game-plan reasoning: parse, retrieve components, compose, and ask."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.build_lab import (
    LearnerProfile,
    build_game_plan,
    known_plan_part_ids,
    parse_game_request,
    plan_reply,
)
from bioglow.build_lab.content import (
    household_records,
    inventory_from_availability,
    known_design_ids,
)
from bioglow.config import Settings

IDEA = "a game to pick up dead animals for disposal"


def _plan(**kwargs):
    return build_game_plan(
        IDEA,
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        **kwargs,
    )


def test_parser_sends_function_queries_not_the_whole_sentence() -> None:
    intent = parse_game_request(
        IDEA, inventory=inventory_from_availability()
    )

    assert {"lift", "hold", "roll"} <= set(intent.roles)
    assert intent.queries
    for query in intent.queries:
        assert query.text != IDEA
        assert query.capability
        assert query.expected_builds
    lift = next(query for query in intent.queries if query.role == "lift")
    hold = next(query for query in intent.queries if query.role == "hold")
    roll = next(query for query in intent.queries if query.role == "roll")
    assert "lift" in lift.text
    assert "grab" in hold.text
    assert "cart" in roll.text


def test_parser_keeps_a_reviewed_mechanism_word() -> None:
    intent = parse_game_request(
        "a game that rolls a ball down a ramp",
        inventory=inventory_from_availability(),
    )

    roll = next(query for query in intent.queries if query.role == "roll")
    assert "ramp" in roll.text


def test_core_plan_combines_a_grounded_core_and_a_cart() -> None:
    plan = _plan()

    assert plan.strategy == "core"
    assert [component.build_id for component in plan.components] == [
        "weightlifter",
        "wheels-and-axles",
    ]
    assert plan.components[0].capabilities == ("lift", "hold")
    assert plan.integration_steps
    assert plan.integration_steps[0].review_state == "needs_coach_review"
    assert any("Retrieval query" in item for item in plan.reasoning)
    assert any("Weightlifter" in item for item in plan.reasoning)


def test_split_strategy_uses_one_component_per_job() -> None:
    plan = _plan(answers={"strategy": "split"})

    assert plan.strategy == "split"
    assert [component.build_id for component in plan.components] == [
        "levers",
        "trash-monster-machine",
        "wheels-and-axles",
    ]
    assert all(len(component.capabilities) == 1 for component in plan.components)


def test_plan_parts_are_reviewed_catalog_ids() -> None:
    plan = _plan()
    known = known_design_ids()

    assert known_plan_part_ids(plan)
    for component in plan.components:
        for part in component.parts:
            if part.part_id is not None:
                assert part.part_id in known


def test_plan_parts_carry_small_reviewed_image_urls() -> None:
    plan = _plan()
    images = [
        part.image_url
        for component in plan.components
        for part in component.parts
        if part.image_url
    ]

    assert images
    assert all(url.startswith("/media/") for url in images)
    assert all(
        url.endswith((".png", ".jpg", ".jpeg")) for url in images
    )


def test_plan_steps_carry_page_image_urls() -> None:
    plan = _plan()
    steps = [
        step
        for component in plan.components
        for step in component.steps
        if step.image_url
    ]

    assert steps
    assert all(
        "/pages/" in (step.image_url or "") for step in steps
    )


def test_build_board_parts_carry_image_urls() -> None:
    from bioglow.session_catalog import build_detail

    detail = build_detail("levers")
    assert detail is not None
    assert any(part.get("image_url") for part in detail["parts"])


def test_household_conversion_has_real_steps() -> None:
    records = household_records()

    assert records
    assert all(record.conversion_steps for record in records)

    plan = build_game_plan(
        "a maze game",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
    )

    assert plan.household
    conversion = plan.household[0]
    assert conversion.steps
    assert conversion.review_state == "authored"
    record = next(
        item
        for item in records
        if item.household_id == conversion.household_id
    )
    assert record.conversion_steps == conversion.steps


def test_integration_steps_are_proposals_not_source_steps() -> None:
    plan = _plan()

    assert plan.integration_steps
    for step in plan.integration_steps:
        assert step.review_state == "needs_coach_review"
        assert step.connects
        assert step.why


def test_answers_advance_one_question_at_a_time() -> None:
    plan = _plan()

    assert plan.next_question is not None
    assert plan.next_question.kind == "strategy"
    assert not plan.can_approve

    plan = _plan(answers={"strategy": "split"})
    assert plan.next_question is not None
    assert plan.next_question.kind in {"load", "goal"}

    plan = _plan(
        answers={
            "strategy": "split",
            "load": "a soft toy",
            "goal": "finish line",
        }
    )
    assert plan.next_question is not None
    assert plan.next_question.kind == "connection"

    plan = _plan(
        answers={
            "strategy": "split",
            "load": "a soft toy",
            "goal": "finish line",
            "connection": "side by side",
        }
    )
    assert plan.next_question is None
    assert plan.can_approve


def test_approval_is_explicit() -> None:
    answers = {
        "strategy": "split",
        "load": "a soft toy",
        "goal": "finish line",
        "connection": "side by side",
    }
    draft = _plan(answers=answers)
    approved = _plan(answers=answers, approved=True)

    assert draft.review_state == "needs_coach_review"
    assert not draft.approved
    assert approved.approved
    assert approved.review_state == "approved"


def test_passenger_request_starts_from_the_bus_not_a_crane() -> None:
    plan = build_game_plan(
        "a game that picks up friends from school",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
    )

    assert plan.intent.passenger
    assert [component.build_id for component in plan.components] == ["big-bus"]
    assert "bus" in plan_reply(plan).lower()


def test_alternatives_include_a_different_approach() -> None:
    plan = _plan()

    strategies = {approach.strategy for approach in plan.alternatives}
    assert "split" in strategies
    assert "simple" in strategies


def test_bigger_adds_a_path_for_a_one_job_plan() -> None:
    plan = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "bigger"},
    )

    assert len(plan.components) >= 2
    assert any(
        "route" in component.capabilities for component in plan.components
    )


def test_bigger_finish_line_adds_a_path() -> None:
    plan = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "bigger", "goal": "finish line"},
    )

    assert any(
        "route" in component.capabilities for component in plan.components
    )


def test_bigger_target_adds_a_target_component() -> None:
    plan = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "bigger", "goal": "target"},
    )

    assert any(
        "aim" in component.capabilities for component in plan.components
    )


def test_bigger_side_by_side_does_not_add_a_path() -> None:
    plan = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "bigger", "goal": "side by side"},
    )

    assert not any(
        component.capabilities
        and {"route", "aim"}.intersection(component.capabilities)
        for component in plan.components
    )


def test_simple_plan_offers_component_swaps() -> None:
    plan = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "simple"},
    )

    assert plan.components
    assert plan.components[0].alternatives


def test_simple_finish_line_keeps_one_build() -> None:
    plan = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "simple", "goal": "finish line"},
    )

    assert len(plan.components) == 1
    assert not any(
        "route" in component.capabilities for component in plan.components
    )


def test_selected_build_swaps_the_core_component() -> None:
    plan = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        selected_builds={"core": "go-cart"},
    )

    assert [component.build_id for component in plan.components] == [
        "go-cart"
    ]


def test_bigger_keeps_the_current_simple_build() -> None:
    simple = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "simple"},
    )
    kept = simple.components[0].build_id

    bigger = build_game_plan(
        "a game that rolls a car down a ramp",
        inventory=inventory_from_availability(),
        child=LearnerProfile(kind="child", age_band="builder"),
        answers={"strategy": "bigger"},
        selected_builds={"core": kept},
    )

    assert bigger.components[0].build_id == kept
    assert any(
        "route" in component.capabilities for component in bigger.components
    )


def test_bigger_keeps_the_current_core_and_adds_a_base() -> None:
    plan = _plan(answers={"strategy": "bigger"})
    build_ids = [component.build_id for component in plan.components]

    assert "weightlifter" in build_ids
    assert "wheels-and-axles" in build_ids
    assert "treehouse-camp-session-4" in build_ids
    assert any(
        approach.strategy == "bigger" for approach in plan.alternatives
    )


def test_game_plan_endpoint(tmp_path: Path) -> None:
    settings = replace(
        Settings.from_env(),
        db_path=tmp_path / "auth.sqlite3",
        media_dir=tmp_path / "media",
        team_name="Test Club",
        team_code="TEAM1234",
        coach_pin="246810",
        openai_api_key=None,
        gemini_api_key=None,
    )
    store = KidStore(settings.db_path, settings.team_name, settings.team_code)
    client = TestClient(
        create_app(
            web_dist=tmp_path / "missing-web",
            kid_store=store,
            settings=settings,
        )
    )
    entered = client.post(
        "/api/enter", json={"team_code": "TEAM1234"}
    ).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )

    response = client.post(
        "/api/game-lab/plan",
        json={"text": IDEA, "answers": {"strategy": "split"}},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["plan"]["strategy"] == "split"
    assert body["plan"]["components"][0]["build_id"] == "levers"
    assert body["plan"]["intent"]["queries"]
    assert body["reply"]
    assert body["next_question"]["kind"] in {"load", "goal"}


def test_game_plan_endpoint_rejects_blank_idea(tmp_path: Path) -> None:
    settings = replace(
        Settings.from_env(),
        db_path=tmp_path / "auth.sqlite3",
        media_dir=tmp_path / "media",
        team_name="Test Club",
        team_code="TEAM1234",
        coach_pin="246810",
        openai_api_key=None,
        gemini_api_key=None,
    )
    store = KidStore(settings.db_path, settings.team_name, settings.team_code)
    client = TestClient(
        create_app(
            web_dist=tmp_path / "missing-web",
            kid_store=store,
            settings=settings,
        )
    )
    entered = client.post(
        "/api/enter", json={"team_code": "TEAM1234"}
    ).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )

    response = client.post("/api/game-lab/plan", json={"text": "   "})

    assert response.status_code == 422
