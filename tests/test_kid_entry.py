"""Team entry, avatar selection, modes, and the visitor boundary."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore, MemberLimitError
from bioglow.api.main import create_app
from bioglow.config import Settings


def _school(tmp_path: Path) -> tuple[TestClient, KidStore, Settings]:
    settings = replace(
        Settings.from_env(),
        db_path=tmp_path / "auth.sqlite3",
        team_name="Test Club",
        team_code="TEAM1234",
        coach_pin="246810",
    )
    store = KidStore(settings.db_path, settings.team_name, settings.team_code)
    app = create_app(
        web_dist=tmp_path / "missing-web-build",
        kid_store=store,
        settings=settings,
    )
    return TestClient(app), store, settings


def _team_id(store: KidStore) -> str:
    team = store.team_for_code("TEAM1234")
    assert team is not None
    return team.id


def _assert_secure_cookie(cookie: str) -> None:
    lowered = cookie.lower()
    assert "httponly" in lowered
    assert "samesite=strict" in lowered


def test_invalid_team_code_is_rejected(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)

    response = client.post("/api/enter", json={"team_code": "NOPE"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert "That code didn't work" in response.json()["error"]["message"]
    assert "set-cookie" not in response.headers


def test_valid_team_code_lists_default_avatars_and_sets_cookie(
    tmp_path: Path,
) -> None:
    client, _, _ = _school(tmp_path)

    response = client.post("/api/enter", json={"team_code": "TEAM1234"})

    assert response.status_code == 200
    body = response.json()
    assert body["account"] == "pending"
    assert len(body["avatars"]) == 4
    assert {avatar["age_band"] for avatar in body["avatars"]} == {"5-7", "8-12"}
    _assert_secure_cookie(response.headers["set-cookie"])


def test_select_member_returns_profile_and_mode(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)
    entered = client.post("/api/enter", json={"team_code": "TEAM1234"}).json()
    avatar = entered["avatars"][0]

    response = client.post(
        "/api/select-member", json={"member_id": avatar["id"]}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["account"] == "member"
    assert body["member"]["nickname"] == avatar["nickname"]
    assert body["mode"] == avatar["mode"]
    assert body["permissions"]["projects"] is True

    restored = client.get("/api/session").json()
    assert restored["account"] == "member"
    assert restored["member"]["id"] == avatar["id"]


def test_mode_derives_from_age_band_and_can_be_overridden(
    tmp_path: Path,
) -> None:
    _, store, _ = _school(tmp_path)
    team_id = _team_id(store)

    sprout = store.add_member(
        team_id,
        nickname="Pip",
        avatar="leaf",
        age_band="5-7",
    )
    builder = store.add_member(
        team_id,
        nickname="Rex",
        avatar="bolt",
        age_band="8-12",
        mode="sprout",
    )

    assert sprout.mode == "sprout"
    assert builder.mode == "sprout"


def test_thirteenth_avatar_is_rejected(tmp_path: Path) -> None:
    _, store, _ = _school(tmp_path)
    team_id = _team_id(store)
    for index in range(8):
        store.add_member(
            team_id,
            nickname=f"Member {index}",
            avatar="sun",
            age_band="8-12",
        )

    with pytest.raises(MemberLimitError):
        store.add_member(
            team_id,
            nickname="Thirteen",
            avatar="sky",
            age_band="8-12",
        )


def test_visitor_session_hides_private_surfaces(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)

    response = client.post(
        "/api/enter", json={"team_code": "TEAM1234", "visitor": True}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["account"] == "visitor"
    assert "avatars" not in body
    assert body["permissions"] == {
        "session_boards": True,
        "games": True,
        "builds": True,
        "avatars": False,
        "projects": False,
        "profile": False,
    }
    _assert_secure_cookie(response.headers["set-cookie"])

    assert client.get("/api/avatars").status_code == 403
    assert client.get("/api/profile").status_code == 403
    assert client.get("/api/projects").status_code == 403
    assert client.get("/api/session").json()["account"] == "visitor"


def test_pending_session_can_switch_to_visitor(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})

    response = client.post("/api/enter/visitor", json={"mode": "sprout"})

    assert response.status_code == 200
    body = response.json()
    assert body["account"] == "visitor"
    assert body["mode"] == "sprout"
    assert body["permissions"]["avatars"] is False


def test_visitor_cannot_select_member(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)
    client.post(
        "/api/enter", json={"team_code": "TEAM1234", "visitor": True}
    )

    response = client.post(
        "/api/select-member", json={"member_id": "member-anything"}
    )

    assert response.status_code == 403


def test_unknown_member_is_rejected(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})

    response = client.post(
        "/api/select-member", json={"member_id": "member-missing"}
    )

    assert response.status_code == 404


def test_coach_pin_login_sets_http_only_cookie(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)

    rejected = client.post("/api/coach/login", json={"pin": "wrong"})
    accepted = client.post("/api/coach/login", json={"pin": "246810"})

    assert rejected.status_code == 401
    assert accepted.status_code == 200
    assert accepted.json()["account"] == "coach"
    assert accepted.json()["expires_in"] == 900
    _assert_secure_cookie(accepted.headers["set-cookie"])


def test_exit_clears_the_session(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})

    exited = client.post("/api/exit")

    assert exited.status_code == 200
    assert client.get("/api/session").status_code == 401


def test_member_projects_placeholder_is_available(tmp_path: Path) -> None:
    client, _, _ = _school(tmp_path)
    entered = client.post("/api/enter", json={"team_code": "TEAM1234"}).json()
    client.post(
        "/api/select-member",
        json={"member_id": entered["avatars"][0]["id"]},
    )

    assert client.get("/api/projects").json() == {"projects": []}


def test_idle_kid_session_expires_after_fifteen_minutes(
    tmp_path: Path,
) -> None:
    import sqlite3
    from datetime import UTC, datetime, timedelta

    client, _store, settings = _school(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})
    assert client.get("/api/session").status_code == 200

    idle = (datetime.now(UTC) - timedelta(minutes=16)).isoformat()
    connection = sqlite3.connect(str(settings.db_path))
    try:
        connection.execute(
            "UPDATE kid_sessions SET last_seen_at = ?", (idle,)
        )
        connection.commit()
    finally:
        connection.close()

    expired = client.get("/api/session")

    assert expired.status_code == 401
    connection = sqlite3.connect(str(settings.db_path))
    try:
        remaining = connection.execute(
            "SELECT COUNT(*) FROM kid_sessions"
        ).fetchone()[0]
    finally:
        connection.close()
    assert remaining == 0


def test_idle_visitor_session_expires_after_two_hours(
    tmp_path: Path,
) -> None:
    import sqlite3
    from datetime import UTC, datetime, timedelta

    client, _store, settings = _school(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})
    visitor = client.post(
        "/api/enter/visitor", json={"mode": "builder"}
    )
    assert visitor.status_code == 200
    assert visitor.json()["account"] == "visitor"

    idle = (datetime.now(UTC) - timedelta(hours=2, seconds=5)).isoformat()
    connection = sqlite3.connect(str(settings.db_path))
    try:
        connection.execute(
            "UPDATE kid_sessions SET last_seen_at = ?", (idle,)
        )
        connection.commit()
    finally:
        connection.close()

    assert client.get("/api/session").status_code == 401

    connection = sqlite3.connect(str(settings.db_path))
    try:
        remaining = connection.execute(
            "SELECT COUNT(*) FROM kid_sessions"
        ).fetchone()[0]
    finally:
        connection.close()
    assert remaining == 0


def test_visitor_survives_fifteen_idle_minutes(tmp_path: Path) -> None:
    import sqlite3
    from datetime import UTC, datetime, timedelta

    client, _store, settings = _school(tmp_path)
    client.post("/api/enter", json={"team_code": "TEAM1234"})
    assert (
        client.post(
            "/api/enter/visitor", json={"mode": "builder"}
        ).status_code
        == 200
    )

    idle = (datetime.now(UTC) - timedelta(minutes=20)).isoformat()
    connection = sqlite3.connect(str(settings.db_path))
    try:
        connection.execute(
            "UPDATE kid_sessions SET last_seen_at = ?", (idle,)
        )
        connection.commit()
    finally:
        connection.close()

    assert client.get("/api/session").status_code == 200
    assert client.get("/api/session").json()["account"] == "visitor"
