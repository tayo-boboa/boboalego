"""Code-free guest entry, with the visitor permission set intact."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.api.rate_limit import _ANON_HITS, ANON_RATE_LIMIT
from bioglow.config import Settings


def _settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "data"
    data_dir.mkdir(exist_ok=True)
    return replace(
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


@pytest.fixture(autouse=True)
def _clear_anon_limits() -> None:
    _ANON_HITS.clear()
    yield
    _ANON_HITS.clear()


def test_guest_entry_needs_no_code(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        response = client.post("/api/visitor", json={"mode": "builder"})
        session = client.get("/api/session")

    assert response.status_code == 200
    body = response.json()
    assert body["account"] == "visitor"
    assert body["permissions"]["session_boards"] is True
    assert body["permissions"]["avatars"] is False
    assert body["permissions"]["projects"] is False
    assert session.status_code == 200
    assert session.json()["account"] == "visitor"


def test_guest_cannot_reach_member_surfaces(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        assert client.post(
            "/api/visitor", json={"mode": "builder"}
        ).status_code == 200
        avatars = client.get("/api/avatars")
        projects = client.get("/api/projects")
        profile = client.get("/api/profile")

    assert avatars.status_code == 403
    assert projects.status_code == 403
    assert profile.status_code == 403


def test_member_entry_still_requires_the_team_code(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        rejected = client.post(
            "/api/enter", json={"team_code": "NOPE"}
        )
        accepted = client.post(
            "/api/enter", json={"team_code": "TEAM1234"}
        )

    assert rejected.status_code == 401
    assert rejected.json()["error"]["code"] == "UNAUTHORIZED"
    assert accepted.status_code == 200
    assert accepted.json()["account"] == "pending"


def test_guest_entry_is_rate_limited(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        for _ in range(ANON_RATE_LIMIT):
            assert (
                client.post(
                    "/api/visitor", json={"mode": "builder"}
                ).status_code
                == 200
            )
        blocked = client.post("/api/visitor", json={"mode": "builder"})

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
