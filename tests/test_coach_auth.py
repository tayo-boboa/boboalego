"""Coach session tokens: signing, expiry, epoch, and login throttle."""

from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.coach_auth import COACH_TOKEN_TTL_SECONDS, CoachAuth
from bioglow.config import Settings

COACH_COOKIE = "bioglow_coach"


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
        coach_pin="coach-me",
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


def _login(client: TestClient, pin: str = "coach-me") -> object:
    return client.post("/api/coach/login", json={"pin": pin})


def test_the_old_literal_cookie_no_longer_works(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        response = client.get(
            "/api/coach/traces",
            headers={"Cookie": f"{COACH_COOKIE}=coach"},
        )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "COACH_EXPIRED"


def test_login_sets_a_signed_httponly_token(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        response = _login(client)
        cookie = client.cookies.get(COACH_COOKIE)
        assert cookie is not None
        assert cookie != "coach"
        assert len(cookie.split(".")) == 5
        protected = client.get("/api/coach/traces")

    assert response.status_code == 200
    assert protected.status_code == 200
    header = response.headers["set-cookie"].lower()
    assert "httponly" in header
    assert "samesite=strict" in header


def test_expired_token_is_rejected(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        auth: CoachAuth = client.app.state.coach_auth
        expired = auth.issue_token(now=time.time() - COACH_TOKEN_TTL_SECONDS - 5)
        response = client.get(
            "/api/coach/traces",
            headers={"Cookie": f"{COACH_COOKIE}={expired}"},
        )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "COACH_EXPIRED"


def test_a_tampered_token_is_rejected(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        token = client.cookies.get(COACH_COOKIE)
        assert token
        replacement = "0" if token[-1] != "0" else "1"
        tampered = token[:-1] + replacement
        response = client.get(
            "/api/coach/traces",
            headers={"Cookie": f"{COACH_COOKIE}={tampered}"},
        )

    assert response.status_code == 403


def test_bumping_the_epoch_invalidates_old_tokens(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        auth: CoachAuth = client.app.state.coach_auth
        assert client.get("/api/coach/traces").status_code == 200
        auth.bump_epoch()
        stale = client.get("/api/coach/traces")
        relogin = _login(client)
        fresh = client.get("/api/coach/traces")

    assert stale.status_code == 403
    assert relogin.status_code == 200
    assert fresh.status_code == 200


def test_session_probe_reflects_the_cookie(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        assert client.get("/api/coach/session").status_code == 403
        _login(client)
        response = client.get("/api/coach/session")

    assert response.status_code == 200
    assert response.json() == {"account": "coach"}


def test_logout_clears_the_cookie(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        assert client.get("/api/coach/traces").status_code == 200
        assert client.post("/api/coach/logout").status_code == 200
        response = client.get("/api/coach/traces")

    assert response.status_code == 403


def test_repeated_failures_lock_login_briefly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        for _ in range(5):
            assert _login(client, "wrong-pin").status_code == 401
        locked = _login(client, "coach-me")
        assert locked.status_code == 429
        assert "Too many attempts" in locked.json()["error"]["message"]

        import bioglow.coach_auth as module

        real_time = time.time
        monkeypatch.setattr(
            module.time, "time", lambda: real_time() + 61
        )
        assert _login(client, "coach-me").status_code == 200


def test_valid_token_survives_a_process_restart(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        token = client.cookies.get(COACH_COOKIE)

    with _client(settings) as client:
        client.cookies.set(COACH_COOKIE, token or "")
        response = client.get("/api/coach/traces")

    assert response.status_code == 200


def test_an_idle_coach_token_expires_after_fifteen_minutes(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        auth: CoachAuth = client.app.state.coach_auth
        idle = auth.issue_token(now=time.time() - 16 * 60)
        response = client.get(
            "/api/coach/traces",
            headers={"Cookie": f"{COACH_COOKIE}={idle}"},
        )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "COACH_EXPIRED"


def test_active_requests_slide_the_coach_window(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        first = client.cookies.get(COACH_COOKIE)
        session = client.get("/api/coach/session")
        second = client.cookies.get(COACH_COOKIE)
        old_still_valid = client.get(
            "/api/coach/session",
            headers={"Cookie": f"{COACH_COOKIE}={first}"},
        )

    assert session.status_code == 200
    assert first and second and first != second
    assert old_still_valid.status_code == 200
