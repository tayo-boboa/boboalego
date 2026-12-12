"""Coach-only credential changes: team code and coach PIN."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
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


def _kid(client: TestClient, code: str = "TEAM1234") -> TestClient:
    entered = client.post("/api/enter", json={"team_code": code})
    assert entered.status_code == 200, entered.text
    client.post(
        "/api/select-member",
        json={"member_id": entered.json()["avatars"][0]["id"]},
    )
    return client


def test_credentials_are_coach_only(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _kid(client)
        read = client.get("/api/coach/credentials")
        write = client.put(
            "/api/coach/credentials",
            json={"current_pin": "coach-me", "coach_pin": "new-secret"},
        )

    assert read.status_code == 403
    assert write.status_code == 403


def test_default_state_warns_about_the_default_pin(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        body = client.get("/api/coach/credentials").json()

    assert body["coach_pin_source"] == "env"
    assert body["team_code_source"] == "env"
    assert body["uses_default_pin"] is True
    assert body["token_ttl_seconds"] == 7200
    assert "coach_pin" not in body
    assert "team_code" not in body
    assert "hash" not in str(body).lower()


def test_current_pin_is_required_to_change_anything(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        response = client.put(
            "/api/coach/credentials",
            json={"current_pin": "wrong-pin", "coach_pin": "new-secret"},
        )

    assert response.status_code == 401


def test_coach_can_rotate_the_coach_pin(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        old_token = client.cookies.get(COACH_COOKIE)
        response = client.put(
            "/api/coach/credentials",
            json={
                "current_pin": "coach-me",
                "coach_pin": "new-secret",
            },
        )
        body = response.json()
        new_token = client.cookies.get(COACH_COOKIE)
        still_signed_in = client.get("/api/coach/traces")
        stale = client.get(
            "/api/coach/traces",
            headers={"Cookie": f"{COACH_COOKIE}={old_token}"},
        )

    assert response.status_code == 200
    assert body["changed"]["coach_pin"] is True
    assert body["coach_pin_source"] == "coach"
    assert body["uses_default_pin"] is False
    assert new_token and new_token != old_token
    assert still_signed_in.status_code == 200
    assert stale.status_code == 403

    with _client(settings) as client:
        assert _login(client, "coach-me").status_code == 401
        assert _login(client, "new-secret").status_code == 200


def test_coach_can_rotate_the_team_code_and_kids_are_signed_out(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    kid = _client(settings)
    coach = _client(settings)
    try:
        _kid(kid)
        assert kid.get("/api/session").status_code == 200
        _login(coach)
        response = coach.put(
            "/api/coach/credentials",
            json={
                "current_pin": "coach-me",
                "team_code": "NEWCODE9",
            },
        )
        body = response.json()
        revoked = kid.get("/api/session")
        stale_code = kid.post(
            "/api/enter", json={"team_code": "TEAM1234"}
        )
        new_code = kid.post(
            "/api/enter", json={"team_code": "NEWCODE9"}
        )
    finally:
        kid.close()
        coach.close()

    assert response.status_code == 200
    assert body["changed"]["team_code"] is True
    assert body["team_code_source"] == "coach"
    assert revoked.status_code == 401
    assert stale_code.status_code != 200
    assert new_code.status_code == 200


def test_rotation_survives_a_restart(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        assert (
            client.put(
                "/api/coach/credentials",
                json={
                    "current_pin": "coach-me",
                    "coach_pin": "new-secret",
                    "team_code": "NEWCODE9",
                },
            ).status_code
            == 200
        )

    with _client(settings) as client:
        body = client.get("/api/coach/credentials")
        assert body.status_code == 403
        assert _login(client, "coach-me").status_code == 401
        assert _login(client, "new-secret").status_code == 200
        state = client.get("/api/coach/credentials").json()
        entered = client.post(
            "/api/enter", json={"team_code": "NEWCODE9"}
        )

    assert state["coach_pin_source"] == "coach"
    assert state["team_code_source"] == "coach"
    assert state["uses_default_pin"] is False
    assert entered.status_code == 200


def test_invalid_pin_does_not_rotate_the_team_code(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        rejected = client.put(
            "/api/coach/credentials",
            json={
                "current_pin": "coach-me",
                "team_code": "NEWCODE9",
                "coach_pin": "x",
            },
        )
        old_code = client.post(
            "/api/enter", json={"team_code": "TEAM1234"}
        )

    assert rejected.status_code == 422
    assert old_code.status_code == 200


def test_validation_rejects_weak_or_empty_changes(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _login(client)
        empty = client.put(
            "/api/coach/credentials",
            json={"current_pin": "coach-me"},
        )
        short_pin = client.put(
            "/api/coach/credentials",
            json={"current_pin": "coach-me", "coach_pin": "abc"},
        )
        short_code = client.put(
            "/api/coach/credentials",
            json={"current_pin": "coach-me", "team_code": "abc"},
        )
        spaced = client.put(
            "/api/coach/credentials",
            json={"current_pin": "coach-me", "team_code": "TWO WORDS"},
        )
        same_pin = client.put(
            "/api/coach/credentials",
            json={"current_pin": "coach-me", "coach_pin": "coach-me"},
        )

    assert empty.status_code == 422
    assert short_pin.status_code == 422
    assert short_code.status_code == 422
    assert spaced.status_code == 422
    assert same_pin.status_code == 422
