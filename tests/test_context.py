"""T-014: golden intents, child-scoped context, and the 10k budget."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

import bioglow.context as context_module  # noqa: E402
from bioglow.api.auth import Member  # noqa: E402
from bioglow.build_lab.content import InventorySnapshot  # noqa: E402
from bioglow.context import (  # noqa: E402
    MAX_CHUNKS,
    MAX_CONTEXT_TOKENS,
    build_context,
    render_context,
)
from bioglow.ingest.chunk import count_tokens  # noqa: E402
from bioglow.orchestrator import (  # noqa: E402
    INTENTS,
    IntentModel,
    classify_intent,
    route_request,
)
from bioglow.retrieval import IndexFilters, RetrievalHit  # noqa: E402

TEAM_ID = "team-alpha"


def member(
    member_id: str,
    *,
    nickname: str = "Robin",
    team_id: str = TEAM_ID,
    age_band: str = "8-12",
    mode: str = "builder",
    interests: tuple[str, ...] = ("frogs", "rainbows"),
) -> Member:
    return Member(
        id=member_id,
        team_id=team_id,
        nickname=nickname,
        avatar="fox",
        age_band=age_band,  # type: ignore[arg-type]
        mode=mode,  # type: ignore[arg-type]
        interests=interests,
    )


def inventory(part_count: int = 8) -> InventorySnapshot:
    return InventorySnapshot(
        schema_version="1.0",
        snapshot_id="test-snapshot",
        source="fixture",
        tiers={
            "main_inventory": {
                f"part-{index}": index + 1 for index in range(part_count)
            },
            "set_45345": {"part-0": 2},
        },
    )


def hit(chunk_id: str, text: str, *, session: int = 5) -> RetrievalHit:
    return RetrievalHit(
        chunk_id=chunk_id,
        score=0.5,
        metadata={
            "doc_id": "session-guide",
            "title": f"Chunk {chunk_id}",
            "session": session,
            "page": 1,
            "slide": 1,
        },
        text=text,
    )


GOLDEN_INTENTS = (
    ("What do we do today?", "session_plan"),
    ("Plan session 5 for 75 minutes", "session_plan"),
    ("What is biodiversity?", "question"),
    ("Why do leaves need sunlight?", "question"),
    ("I want an idea for a rainforest build", "idea"),
    ("What should we build today?", "idea"),
    ("Make a game where we roll a ball", "game_co_creation"),
    ("How do we play our game?", "game_co_creation"),
    ("What did we build last time?", "project_recall"),
    ("Do you remember our project?", "project_recall"),
    ("Tell me about our treehouse.", "project_recall"),
)


@pytest.mark.parametrize(("message", "expected"), GOLDEN_INTENTS)
def test_golden_intents_classify_by_rule(message: str, expected: str) -> None:
    decision = classify_intent(message)

    assert decision.intent == expected
    assert decision.source == "rule"


def test_unknown_intent_falls_back_to_question() -> None:
    for message in ("Purple elephant umbrella", "Tell me about habitats", ""):
        decision = classify_intent(message)
        assert decision.intent == "question"
        assert decision.source == "default"


def test_session_number_is_extracted_and_validated() -> None:
    assert classify_intent("What happens in session 5?").session_number == 5
    assert classify_intent("What happens in session 12?").session_number is None


def test_model_is_only_asked_when_rules_tie() -> None:
    calls: list[str] = []

    class FakeModel:
        def classify(self, message: str, intents: tuple[str, ...]) -> str:
            calls.append(message)
            assert "game_co_creation" in intents
            return "game_co_creation"

    model: IntentModel = FakeModel()

    # "game plan" scores the same for session_plan and game_co_creation.
    decision = classify_intent("game plan", model=model)
    assert decision.intent == "game_co_creation"
    assert decision.source == "model"
    assert len(calls) == 1

    # A clear rule match never calls the model.
    clear = classify_intent("What is biodiversity?", model=model)
    assert clear.intent == "question"
    assert clear.source == "rule"
    assert len(calls) == 1


def test_model_can_resolve_an_unknown_message() -> None:
    class FakeModel:
        def classify(self, message: str, intents: tuple[str, ...]) -> str:
            return "idea"

    decision = classify_intent("hmm", model=FakeModel())

    assert decision.intent == "idea"
    assert decision.source == "model"
    assert decision.ambiguous is True


def test_context_is_scoped_to_the_active_member() -> None:
    robin = member("member-robin", nickname="Robin")
    sam = member("member-sam", nickname="Sam")
    open_items = (
        {"member_id": "member-robin", "title": "finish the treehouse"},
        {"member_id": "member-sam", "title": "paint the volcano"},
        {"title": "unowned note"},
    )
    projects = (
        {"member_id": "member-robin", "title": "Robin's frog garden"},
        {"member_id": "member-sam", "title": "Sam's secret lab"},
    )

    bundle = build_context(
        message="What do we do today?",
        intent="session_plan",
        member=robin,
        team_id=TEAM_ID,
        inventory=inventory(),
        open_items=open_items,
        recent_projects=projects,
    )

    assert bundle.profile is not None
    assert bundle.profile.member_id == "member-robin"
    assert [item["title"] for item in bundle.open_items] == [
        "finish the treehouse"
    ]
    assert [item["title"] for item in bundle.recent_projects] == [
        "Robin's frog garden"
    ]
    rendered = render_context(bundle)
    assert "paint the volcano" not in rendered
    assert "Sam's secret lab" not in rendered
    assert sam.nickname not in rendered


def test_context_rejects_a_member_from_another_team() -> None:
    outsider = member("member-other", team_id="team-beta")

    with pytest.raises(ValueError, match="active team"):
        build_context(
            message="What do we do today?",
            intent="session_plan",
            member=outsider,
            team_id=TEAM_ID,
            inventory=inventory(),
        )


def test_visitor_gets_no_profile_or_personal_items() -> None:
    bundle = build_context(
        message="What do we do today?",
        intent="session_plan",
        member=None,
        team_id=TEAM_ID,
        inventory=inventory(),
        open_items=({"member_id": "member-robin", "title": "private"},),
        recent_projects=(
            {"member_id": "member-robin", "title": "private project"},
        ),
    )

    assert bundle.profile is None
    assert bundle.open_items == ()
    assert bundle.recent_projects == ()
    assert "private" not in render_context(bundle)


def test_profile_text_drives_a_second_personalization_query(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    robin = member("member-robin", interests=("frogs", "rainbows"))
    calls: list[tuple[str, IndexFilters]] = []

    def fake_retrieve(
        index: object,
        query: str,
        *,
        filters: IndexFilters,
        final_limit: int,
    ) -> tuple[object, ...]:
        calls.append((query, filters))
        return ()

    monkeypatch.setattr(context_module, "retrieve", fake_retrieve)

    bundle = build_context(
        message="What should we build?",
        intent="idea",
        member=robin,
        team_id=TEAM_ID,
        session_number=5,
        inventory=inventory(),
        index=object(),  # type: ignore[arg-type]
    )

    assert len(calls) == 2
    assert calls[0][0] == "What should we build?"
    personalization = calls[1][0]
    assert "frogs" in personalization
    assert "rainbows" in personalization
    assert "8-12" in personalization
    assert "builder" in personalization
    filters = calls[1][1]
    assert filters.visibility == "kid"
    assert filters.approved is True
    assert filters.session == 5
    assert filters.age_band == "8-12"
    assert bundle.personalization_query == personalization


def test_context_stays_under_the_ten_thousand_token_budget() -> None:
    robin = member("member-robin")
    hits = tuple(
        hit(f"chunk-{index}", "rainforest " * 4000) for index in range(30)
    )

    bundle = build_context(
        message="What do we do today?",
        intent="session_plan",
        member=robin,
        team_id=TEAM_ID,
        session_number=5,
        inventory=inventory(part_count=400),
        open_items=tuple(
            {
                "member_id": "member-robin",
                "title": f"open item {index}",
                "detail": "a very long note " * 50,
            }
            for index in range(50)
        ),
        recent_projects=tuple(
            {
                "member_id": "member-robin",
                "title": f"project {index}",
                "detail": "another long note " * 50,
            }
            for index in range(50)
        ),
        retrieval_hits=hits,
    )

    assert bundle.max_tokens == 10_000 == MAX_CONTEXT_TOKENS
    assert bundle.token_count <= MAX_CONTEXT_TOKENS
    assert bundle.token_count == count_tokens(render_context(bundle))
    assert len(bundle.chunks) <= MAX_CHUNKS
    assert bundle.truncated is True


def test_a_small_budget_still_fits_and_reports_truncation() -> None:
    robin = member("member-robin")
    hits = tuple(hit(f"chunk-{index}", "rainforest " * 4000) for index in range(5))

    bundle = build_context(
        message="What do we do today?",
        intent="session_plan",
        member=robin,
        team_id=TEAM_ID,
        session_number=5,
        inventory=inventory(part_count=400),
        retrieval_hits=hits,
        max_tokens=200,
    )

    assert bundle.token_count <= 200
    assert bundle.token_count == count_tokens(render_context(bundle))
    assert bundle.truncated is True


def test_route_request_routes_and_builds_one_scoped_context() -> None:
    robin = member("member-robin")
    routed = route_request(
        message="What should we build today?",
        member=robin,
        team_id=TEAM_ID,
        inventory=inventory(),
        open_items=(
            {"member_id": "member-robin", "title": "robin item"},
            {"member_id": "member-sam", "title": "sam item"},
        ),
    )

    assert routed.decision.intent == "idea"
    assert routed.context.profile is not None
    assert routed.context.profile.member_id == "member-robin"
    assert [item["title"] for item in routed.context.open_items] == [
        "robin item"
    ]
    assert routed.context.max_tokens == MAX_CONTEXT_TOKENS
    assert routed.context.token_count <= MAX_CONTEXT_TOKENS


def test_every_rule_intent_is_a_known_intent() -> None:
    assert set(INTENTS) == {
        "session_plan",
        "question",
        "idea",
        "game_co_creation",
        "project_recall",
    }
