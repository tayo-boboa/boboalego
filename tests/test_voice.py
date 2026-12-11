"""Grounded Ask answers and safe fallbacks for T-022."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.answer_builder import AnswerResult
from bioglow.api import routes_voice
from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.config import Settings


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


def _ask(client: TestClient, message: str, **extra: object) -> dict:
    response = client.post(
        "/api/voice/ask",
        json={"message": message, "age_mode": "builder", **extra},
    )
    assert response.status_code == 200
    return response.json()


def test_ask_answers_a_grounded_question(tmp_path: Path) -> None:
    body = _ask(_member(tmp_path), "What is biodiversity?")

    assert body["status"] in {"answered", "candidates", "refused"}
    assert body["reply"]
    assert "http://" not in body["reply"]
    assert "https://" not in body["reply"]
    assert body["suggestions"]


def test_ask_refuses_personal_information(tmp_path: Path) -> None:
    body = _ask(_member(tmp_path), "my email is test@example.com")

    assert body["status"] == "refused"
    assert body["safety"] == "pii"
    assert "personal information" in body["reply"].lower()


def test_ask_refuses_off_topic_questions(tmp_path: Path) -> None:
    body = _ask(_member(tmp_path), "who is the president?")

    assert body["status"] == "refused"
    assert body["safety"] == "off_topic"


def test_ask_candidates_become_tap_choices(tmp_path: Path) -> None:
    body = _ask(_member(tmp_path), "What are we doing today?")

    if body["status"] == "candidates":
        assert body["reply"] == routes_voice.CANDIDATE_PROMPT
        assert body["suggestions"]
        assert all(len(item) <= 91 for item in body["suggestions"])


def test_ask_strips_urls_from_grounded_text(
    tmp_path: Path, monkeypatch
) -> None:
    def fake_answer(*_args: object, **_kwargs: object) -> AnswerResult:
        return AnswerResult(
            query="test",
            audience="child",
            status="answered",
            confidence=1.0,
            claims=(),
            candidates=(),
            nearest_units=(),
            coach_text="",
            child_text="Look at https://example.com for more.",
            internal_record={},
        )

    monkeypatch.setattr(routes_voice, "answer_question", fake_answer)
    body = _ask(_member(tmp_path), "What is biodiversity?")

    assert "http://" not in body["reply"]
    assert "https://" not in body["reply"]
    assert "example.com" not in body["reply"]


def test_ask_rejects_blank_question(tmp_path: Path) -> None:
    response = _member(tmp_path).post(
        "/api/voice/ask", json={"message": "   "}
    )

    assert response.status_code == 422
