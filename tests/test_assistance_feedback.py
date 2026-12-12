"""Thumbs feedback semantics and API (ADR-0022)."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.config import Settings


def _settings(tmp_path: Path, **overrides: object) -> Settings:
    data_dir = tmp_path / "data"
    data_dir.mkdir(exist_ok=True)
    base = replace(
        Settings.from_env(),
        root=tmp_path,
        data_dir=data_dir,
        chroma_dir=data_dir / "chroma",
        media_dir=data_dir / "media",
        db_path=data_dir / "auth.sqlite3",
        team_name="Test Club",
        team_code="TEAM1234",
        coach_pin="246810",
        openai_api_key=None,
        gemini_api_key=None,
        groq_api_key=None,
        openrouter_api_key=None,
        assistance_trace=False,
        assistance_trace_content="none",
    )
    return replace(base, **overrides)


def _client(settings: Settings) -> TestClient:
    store = KidStore(
        settings.db_path, settings.team_name, settings.team_code
    )
    return TestClient(
        create_app(
            web_dist=settings.data_dir / "missing-web",
            kid_store=store,
            settings=settings,
        )
    )


def _member(client: TestClient) -> TestClient:
    entered = client.post(
        "/api/enter", json={"team_code": "TEAM1234"}
    ).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )
    return client


def _ask(client: TestClient) -> str:
    response = client.post(
        "/api/voice/ask", json={"message": "What is biodiversity?"}
    )
    body = response.json()
    request_id = body.get("request_id")
    assert isinstance(request_id, str)
    return request_id


def _feedback_rows(db_path: Path) -> list[tuple[str, str, int]]:
    connection = sqlite3.connect(str(db_path))
    try:
        return [
            (str(row[0]), str(row[1]), int(row[2]))
            for row in connection.execute(
                "SELECT run_id, source, value FROM assistance_feedback"
            )
        ]
    finally:
        connection.close()


def test_feedback_is_rejected_when_capture_is_off(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=False)
    with _client(settings) as client:
        _member(client)
        response = client.post(
            "/api/voice/ask", json={"message": "What is a habitat?"}
        )
        assert "request_id" not in response.json()
        vote = client.put(
            "/api/assistance/feedback/not-a-run", json={"value": "up"}
        )

    assert vote.status_code == 409


def test_unknown_run_is_not_found(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    with _client(settings) as client:
        _member(client)
        response = client.put(
            "/api/assistance/feedback/missing-run", json={"value": "up"}
        )

    assert response.status_code == 404


def test_invalid_value_is_rejected(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)
        response = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "sideways"},
        )

    assert response.status_code == 422


def test_vote_changes_and_clears(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)

        up = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up"},
        )
        assert up.status_code == 200
        assert up.json() == {
            "request_id": request_id,
            "value": "up",
            "note": None,
            "source": "child",
        }

        down = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "down"},
        )
        assert down.json()["value"] == "down"

        cleared = client.delete(
            f"/api/assistance/feedback/{request_id}"
        )
        assert cleared.status_code == 200
        assert cleared.json()["value"] is None

        # Deleting again is idempotent.
        assert (
            client.delete(
                f"/api/assistance/feedback/{request_id}"
            ).status_code
            == 200
        )

    assert _feedback_rows(db_path) == []


def test_last_write_wins_per_source(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)
        client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up"},
        )
        client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "down"},
        )

    rows = _feedback_rows(db_path)
    assert rows == [(request_id, "child", 0)]


def test_foreign_session_cannot_vote(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)
        client.post(
            "/api/enter",
            json={"team_code": "TEAM1234", "visitor": True},
        )
        response = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up"},
        )

    assert response.status_code == 404


def test_storage_failure_returns_503(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)
        runtime = client.app.state.assistance_runtime
        monkeypatch.setattr(
            runtime, "set_feedback", lambda **_kwargs: "error"
        )
        response = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up"},
        )

    assert response.status_code == 503


def test_votes_cascade_with_the_run(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)
        client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up"},
        )
        runtime = client.app.state.assistance_runtime
        runtime._running = True
        runtime._healthy = True
        connection = sqlite3.connect(str(db_path))
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute(
                "DELETE FROM assistance_runs WHERE run_id = ?",
                (request_id,),
            )
            connection.commit()
        finally:
            connection.close()

    assert _feedback_rows(db_path) == []


def test_feedback_does_not_block_the_response_path(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    with _client(settings) as client:
        _member(client)
        started = time.perf_counter()
        request_id = _ask(client)
        client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up"},
        )
        elapsed = time.perf_counter() - started

    assert elapsed < 5.0


def test_note_is_redacted_and_stored_with_the_vote(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)
        response = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={
                "value": "down",
                "note": "My name is Ada and the answer was confusing",
            },
        )
        assert response.status_code == 200
        assert "Ada" not in response.json()["note"]
        assert "[name]" in response.json()["note"]

    connection = sqlite3.connect(str(db_path))
    try:
        stored = connection.execute(
            "SELECT note FROM assistance_feedback WHERE run_id = ?",
            (request_id,),
        ).fetchone()[0]
    finally:
        connection.close()
    assert "Ada" not in (stored or "")
    assert stored


def test_note_is_kept_when_the_thumb_changes_and_can_be_cleared(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        request_id = _ask(client)
        client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "down", "note": "too long"},
        )
        changed = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up"},
        )
        cleared = client.put(
            f"/api/assistance/feedback/{request_id}",
            json={"value": "up", "note": ""},
        )

    assert changed.json()["note"] == "too long"
    assert cleared.json()["note"] == ""
    connection = sqlite3.connect(str(db_path))
    try:
        stored = connection.execute(
            "SELECT note FROM assistance_feedback WHERE run_id = ?",
            (request_id,),
        ).fetchone()[0]
    finally:
        connection.close()
    assert stored == ""
