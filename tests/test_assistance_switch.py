"""Coach capture switch: settings, API, runtime apply, and off semantics."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.app_settings import (
    CONTENT_KEY,
    ENABLED_KEY,
    AppSettingsStore,
    read_capture_state,
    resolve_capture,
)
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


def _coach(client: TestClient) -> TestClient:
    response = client.post(
        "/api/coach/login", json={"pin": "246810"}
    )
    assert response.status_code == 200
    return client


def _kid(client: TestClient) -> TestClient:
    entered = client.post(
        "/api/enter", json={"team_code": "TEAM1234"}
    ).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )
    return client


def test_switch_requires_the_coach_cookie(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        assert client.get("/api/coach/assistance-trace").status_code == 403
        _kid(client)
        assert client.get("/api/coach/assistance-trace").status_code == 403
        assert (
            client.put(
                "/api/coach/assistance-trace", json={"enabled": True}
            ).status_code
            == 403
        )
        assert (
            client.delete(
                "/api/coach/assistance-trace"
            ).status_code
            == 403
        )


def test_get_reports_environment_defaults(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        body = client.get("/api/coach/assistance-trace").json()

    assert body["enabled"] is False
    assert body["enabled_source"] == "env"
    assert body["content_mode"] == "none"
    assert body["content_source"] == "env"
    assert body["env"] == {"enabled": False, "content_mode": "none"}
    assert body["settings_ok"] is True
    assert body["retention_days"] == 30
    assert body["capture"]["enabled"] is False
    assert body["capture"]["healthy"] is True


def test_coach_can_enable_capture_without_a_restart(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        put = client.put(
            "/api/coach/assistance-trace", json={"enabled": True}
        )
        assert put.status_code == 200
        assert put.json()["enabled"] is True
        assert put.json()["enabled_source"] == "coach"
        assert put.json()["capture"]["healthy"] is True

        _kid(client)
        response = client.post(
            "/api/voice/ask", json={"message": "What is biodiversity?"}
        )
        assert "request_id" in response.json()

        health = client.get("/api/health").json()["capture"]
        assert health["enabled"] is True
        assert health["healthy"] is True


def test_content_mode_is_a_separate_opt_in(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        body = client.put(
            "/api/coach/assistance-trace",
            json={"content_mode": "redacted"},
        ).json()

    assert body["content_mode"] == "redacted"
    assert body["content_source"] == "coach"
    assert body["enabled"] is False
    assert body["enabled_source"] == "env"


def test_raw_content_mode_is_rejected(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        response = client.put(
            "/api/coach/assistance-trace",
            json={"content_mode": "raw"},
        )

    assert response.status_code == 422


def test_delete_restores_environment_defaults(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        client.put(
            "/api/coach/assistance-trace",
            json={"enabled": True, "content_mode": "redacted"},
        )
        body = client.delete("/api/coach/assistance-trace").json()
        assert body["enabled"] is False
        assert body["enabled_source"] == "env"
        assert body["content_mode"] == "none"
        assert body["content_source"] == "env"
        assert body["capture"]["enabled"] is False
        assert body["capture"]["healthy"] is True
        assert body["capture"]["written"] == 0

        # Idempotent.
        assert (
            client.delete("/api/coach/assistance-trace").status_code
            == 200
        )


def test_override_survives_a_restart(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        client.put(
            "/api/coach/assistance-trace", json={"enabled": True}
        )

    with _client(settings) as client:
        _coach(client)
        body = client.get("/api/coach/assistance-trace").json()
        assert body["enabled"] is True
        assert body["enabled_source"] == "coach"
        _kid(client)
        response = client.post(
            "/api/voice/ask", json={"message": "What is a habitat?"}
        )
        assert "request_id" in response.json()


def test_invalid_stored_value_degrades_to_env(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    store = AppSettingsStore(settings.db_path)
    store.write({ENABLED_KEY: "maybe", CONTENT_KEY: "sideways"})

    state = read_capture_state(settings)

    assert state.enabled is False
    assert state.enabled_source == "env"
    assert state.settings_ok is False


def test_unreadable_store_degrades_to_env(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.db_path.write_text("not a database", encoding="utf-8")

    state = read_capture_state(settings)

    assert state.enabled is False
    assert state.settings_ok is False


def test_resolution_is_per_field(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path, assistance_trace=True, assistance_trace_content="none"
    )

    state = resolve_capture(
        settings, {CONTENT_KEY: "redacted"}, overrides_ok=True
    )

    assert state.enabled is True
    assert state.enabled_source == "env"
    assert state.content_mode == "redacted"
    assert state.content_source == "coach"
    assert state.settings_ok is True


def test_invalid_env_content_falls_back_to_none(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path, assistance_trace_content="raw"
    )

    state = read_capture_state(settings)

    assert state.content_mode == "none"
    assert state.settings_ok is False


def test_off_stops_the_writer_thread(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        client.put(
            "/api/coach/assistance-trace", json={"enabled": True}
        )
        runtime = client.app.state.assistance_runtime
        assert runtime._thread is not None
        client.put(
            "/api/coach/assistance-trace", json={"enabled": False}
        )
        assert runtime._thread is None


def test_off_keeps_existing_traces(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        client.put(
            "/api/coach/assistance-trace", json={"enabled": True}
        )
        _kid(client)
        client.post(
            "/api/voice/ask", json={"message": "What is biodiversity?"}
        )
        db_path = settings.data_dir / "assistance-traces.sqlite3"
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if db_path.is_file():
                connection = sqlite3.connect(str(db_path))
                try:
                    count = connection.execute(
                        "SELECT COUNT(*) FROM assistance_runs"
                    ).fetchone()[0]
                finally:
                    connection.close()
                if count:
                    break
            time.sleep(0.02)
        assert count == 1

        client.put(
            "/api/coach/assistance-trace", json={"enabled": False}
        )
        connection = sqlite3.connect(str(db_path))
        try:
            count = connection.execute(
                "SELECT COUNT(*) FROM assistance_runs"
            ).fetchone()[0]
        finally:
            connection.close()
    assert count == 1
