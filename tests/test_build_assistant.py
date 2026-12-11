"""Grounded build-page assistance."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from urllib.parse import quote

import httpx
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.assistant_generator import (
    GroqCurriculumGenerator,
    generate_with_fallback,
)
from bioglow.build_assistant import (
    answer_build_question,
    build_page_brief,
    public_brief,
    role_label,
    suggested_prompts,
)
from bioglow.config import Settings
from bioglow.session_catalog import build_detail

CURRICULUM_BUILDS = (
    "bioglow-book-1",
    "animal-alarm-session-3",
    "treehouse-camp-session-4",
    "book2:black-and-white-flying-creature",
    "book2:colorful-flying-creature",
    "book2:amphibious-creature",
    "book2:lift-research-device",
    "book2:hub-and-sensor-frame",
)


def _brief(build_id: str, page: int):
    brief = build_page_brief(build_id, page)
    assert brief is not None
    return brief


def test_book1_step_uses_the_human_page_description() -> None:
    brief = _brief("bioglow-book-1", 3)

    assert brief.goal.startswith("Step 1")
    assert brief.description is not None
    assert "Elevated view of the entire empty green square plate" in brief.description
    assert any("red 2" in piece.label for piece in brief.pieces)
    assert any("green plate from page 2" in piece.label for piece in brief.pieces)
    assert any("Press the red brick" in item for item in brief.instructions)
    assert any("Four red studs" in item for item in brief.verification)
    assert len(brief.hints) == 3
    assert len(brief.facilitator_moves) >= 4


def test_animal_alarm_page_carries_safety_and_pins() -> None:
    brief = _brief("animal-alarm-session-3", 1)

    assert brief.description is not None
    assert "isolated hub is upside down" in brief.description
    assert any("yellow-and-white programmable hub" in p.label for p in brief.pieces)
    assert any("Do not insert pins" in note for note in brief.safety)
    reply = answer_build_question(brief, "Is this safe?")
    assert "Do not insert pins" in reply.text


def test_book2_page_uses_human_step_text_and_parts() -> None:
    brief = _brief("book2:black-and-white-flying-creature", 3)

    assert brief.goal.startswith("Build page 3")
    assert brief.description is None
    assert any("black and white flying creature" in item for item in brief.instructions)
    assert any("white 4x4 slope" in piece.label for piece in brief.pieces)
    assert brief.expected


def test_reference_page_is_not_a_build_task() -> None:
    brief = _brief("bioglow-book-1", 1)

    assert brief.page_kind == "reference"
    assert role_label(brief) == "Reference"
    parts = answer_build_question(brief, "Which pieces do I need?")
    assert "do not need to build from it" in parts.text
    first = answer_build_question(brief, "What do I do first?")
    assert "reference page" in first.text


def test_build_hint_ladder_increments() -> None:
    brief = _brief("bioglow-book-1", 3)

    first = answer_build_question(brief, "I am stuck", hint_level=0)
    second = answer_build_question(brief, "I am still stuck", hint_level=1)
    third = answer_build_question(brief, "One more hint", hint_level=2)

    assert first.intent == "hint"
    assert first.hint_level == 1
    assert second.hint_level == 2
    assert third.hint_level == 3
    assert first.text != second.text
    assert brief.hints[0] not in second.text


def test_build_parts_reply_lists_page_pieces() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(brief, "Which pieces do I need?")

    assert reply.intent == "parts"
    assert "red" in reply.text
    assert "green plate from page 2" in reply.text


def test_build_check_reply_uses_the_assembly_check() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(brief, "Does my build match?")

    assert reply.intent == "check"
    assert "Four red studs" in reply.text


def test_build_idea_is_acknowledged() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(
        brief, "I think we could add a tiny door to the trunk"
    )

    assert reply.intent == "idea"
    assert "love that idea" in reply.text.lower()
    assert "door" in reply.text


def test_build_generic_idea_chip_asks_for_the_idea() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(brief, "I have an idea!")

    assert reply.intent == "idea"
    assert "want to hear it" in reply.text.lower()


def test_build_facilitator_returns_moves_and_citations() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(
        brief, "Give me a 1-minute plan", audience="facilitator"
    )

    assert reply.audience == "facilitator"
    assert "Ask:" in reply.text
    assert "Listen for:" in reply.text
    assert reply.citations
    assert "bioglow-book-1#p003" in reply.citations


def test_build_child_replies_hide_citations() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(brief, "What do I do first?")

    assert reply.citations == ()


def test_build_off_topic_input_is_refused() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(brief, "Open https://example.com")

    assert reply.intent == "refusal"
    assert reply.safety_category == "link"
    assert "https://" not in reply.text


def test_every_curriculum_build_page_has_a_brief() -> None:
    seen = 0
    for build_id in CURRICULUM_BUILDS:
        detail = build_detail(build_id)
        assert detail is not None
        for page in detail["pages"]:
            brief = build_page_brief(build_id, int(page["page"]))
            assert brief is not None, (build_id, page["page"])
            assert brief.goal
            assert brief.expected
            assert brief.hints
            assert brief.citations
            seen += 1
    assert seen >= 100


def test_public_build_brief_does_not_expose_internal_paths() -> None:
    brief = _brief("bioglow-book-1", 3)
    payload = public_brief(brief)

    assert payload["goal"] == brief.goal
    assert payload["role_label"] == "Build step"
    assert "guide_path" not in payload
    assert "coach_checks" not in payload
    assert "instructions" not in payload


def test_build_prompts_change_with_audience() -> None:
    brief = _brief("bioglow-book-1", 3)

    assert "Which pieces do I need?" in suggested_prompts(
        brief, audience="student"
    )
    assert "Give me a 1-minute plan" in suggested_prompts(
        brief, audience="facilitator"
    )


def test_build_scope_points_to_the_next_page() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(
        brief, "What is on the next page?", age_mode="builder"
    )

    assert reply.intent == "scope"
    assert "page 4" in reply.text


def test_build_scope_points_to_a_later_page() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(
        brief, "When do we add the core walls?", age_mode="builder"
    )

    assert reply.intent == "scope"
    assert "page 4" in reply.text


def test_build_scope_does_not_invent_a_page() -> None:
    brief = _brief("bioglow-book-1", 3)

    reply = answer_build_question(
        brief, "What is a volcano?", age_mode="builder"
    )

    assert reply.intent == "scope"
    assert "not on this page" in reply.text.lower()


def test_groq_can_answer_a_build_page() -> None:
    brief = _brief("bioglow-book-1", 3)
    fallback = answer_build_question(
        brief, "What do I do first?", age_mode="sprout"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert "api.groq.com" in str(request.url)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "reply": (
                                        "Look at the green plate and count "
                                        "eight studs in from one edge. Where "
                                        "does the red brick go?"
                                    ),
                                    "suggestions": [],
                                }
                            )
                        }
                    }
                ]
            },
        )

    generator = GroqCurriculumGenerator(
        "test-key", transport=httpx.MockTransport(handler)
    )
    reply = generate_with_fallback(
        generator,
        brief,
        "What do I do first?",
        audience="student",
        age_mode="sprout",
        hint_level=0,
        fallback=fallback,
    )

    assert reply.provider == "groq"
    assert "green plate" in reply.text


def test_build_model_receives_conversation_history() -> None:
    brief = _brief("bioglow-book-1", 3)
    fallback = answer_build_question(
        brief, "What do I do first?", age_mode="sprout"
    )
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read().decode()
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "reply": (
                                        "Look at the green plate and count "
                                        "eight studs in from the edge."
                                    )
                                }
                            )
                        }
                    }
                ]
            },
        )

    generator = GroqCurriculumGenerator(
        "test-key", transport=httpx.MockTransport(handler)
    )
    generate_with_fallback(
        generator,
        brief,
        "What do I do first?",
        audience="student",
        age_mode="sprout",
        hint_level=0,
        fallback=fallback,
        history=({"role": "user", "text": "I opened the SPIKE app"},),
    )

    assert "I opened the SPIKE app" in captured["body"]


def _client(tmp_path: Path) -> TestClient:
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
    return TestClient(
        create_app(
            web_dist=tmp_path / "missing-web",
            kid_store=store,
            settings=settings,
        )
    )


def _member(tmp_path: Path) -> TestClient:
    client = _client(tmp_path)
    entered = client.post("/api/enter", json={"team_code": "TEAM1234"}).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )
    return client


def _visitor(tmp_path: Path) -> TestClient:
    client = _client(tmp_path)
    client.post(
        "/api/enter", json={"team_code": "TEAM1234", "visitor": True}
    )
    return client


def test_build_assistance_endpoint(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get("/api/builds/bioglow-book-1/pages/3/assistance")

    assert response.status_code == 200
    body = response.json()
    assert body["brief"]["role_label"] == "Build step"
    assert body["brief"]["pieces"]
    assert body["starter"]
    assert body["suggestions"]


def test_book2_build_assistance_endpoint(tmp_path: Path) -> None:
    client = _member(tmp_path)
    build_id = quote("book2:black-and-white-flying-creature", safe="")

    response = client.get(f"/api/builds/{build_id}/pages/3/assistance")

    assert response.status_code == 200
    assert response.json()["brief"]["page"] == 3


def test_ask_build_endpoint(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("BIOGLOW_ASSISTANT_PROVIDER", "deterministic")
    client = _member(tmp_path)

    response = client.post(
        "/api/assistance/build",
        json={
            "build_id": "bioglow-book-1",
            "page": 3,
            "message": "What do I do first?",
            "audience": "student",
            "age_mode": "builder",
            "hint_level": 0,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "next"
    assert body["provider"] == "guide"
    assert body["citations"] == []


def test_facilitator_build_endpoint_returns_citations(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("BIOGLOW_ASSISTANT_PROVIDER", "deterministic")
    client = _member(tmp_path)

    response = client.post(
        "/api/assistance/build",
        json={
            "build_id": "bioglow-book-1",
            "page": 3,
            "message": "What should I check?",
            "audience": "facilitator",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert "bioglow-book-1#p003" in body["citations"]


def test_visitor_can_use_build_assistance(tmp_path: Path) -> None:
    client = _visitor(tmp_path)

    response = client.get("/api/builds/animal-alarm-session-3/pages/1/assistance")

    assert response.status_code == 200
    assert response.json()["brief"]["safety"]


def test_pending_account_cannot_use_build_assistance(tmp_path: Path) -> None:
    client = _client(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})

    response = client.get("/api/builds/bioglow-book-1/pages/3/assistance")

    assert response.status_code == 403


def test_unknown_build_page_returns_not_found(tmp_path: Path) -> None:
    client = _member(tmp_path)

    response = client.get("/api/builds/bioglow-book-1/pages/999/assistance")

    assert response.status_code == 404
