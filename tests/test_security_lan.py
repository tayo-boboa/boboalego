"""T-031: security headers, LAN discovery, and rate limits."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.errors import ApiError
from bioglow.api.main import create_app
from bioglow.api.rate_limit import check_rate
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


def test_security_headers_are_always_present(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        response = client.get("/api/health")

    headers = response.headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["X-Robots-Tag"] == "noindex, nofollow"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert "microphone=(self)" in headers["Permissions-Policy"]
    assert headers["Cache-Control"] == "no-store"
    assert "Strict-Transport-Security" not in headers


def test_https_proxy_adds_hsts(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        response = client.get(
            "/api/health", headers={"X-Forwarded-Proto": "https"}
        )

    assert response.headers["Strict-Transport-Security"].startswith(
        "max-age="
    )


def test_static_html_is_not_cached_or_indexed(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    dist = settings.data_dir / "web"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("<html></html>", encoding="utf-8")
    store = KidStore(
        settings.db_path, settings.team_name, settings.team_code
    )
    app = create_app(
        web_dist=dist, kid_store=store, settings=settings
    )
    with TestClient(app) as client:
        response = client.get("/")

    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Robots-Tag"] == "noindex, nofollow"


def test_lan_discovery_is_coach_only_and_lists_private_ips(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import bioglow.api.routes_coach as routes

    monkeypatch.setattr(
        routes, "_lan_addresses", lambda: ["192.168.1.20", "10.0.0.5"]
    )
    settings = _settings(tmp_path)
    with _client(settings) as client:
        assert client.get("/api/coach/network").status_code == 403
        client.post("/api/coach/login", json={"pin": "coach-me"})
        response = client.get("/api/coach/network")

    body = response.json()
    assert response.status_code == 200
    assert body["origin"].startswith("http://")
    assert body["port"] == 8000
    assert body["lan_urls"] == [
        "http://192.168.1.20:8000",
        "http://10.0.0.5:8000",
    ]


def test_lan_discovery_uses_the_forwarded_proto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import bioglow.api.routes_coach as routes

    monkeypatch.setattr(routes, "_lan_addresses", lambda: [])
    settings = _settings(tmp_path)
    with _client(settings) as client:
        client.post("/api/coach/login", json={"pin": "coach-me"})
        body = client.get(
            "/api/coach/network",
            headers={"X-Forwarded-Proto": "https"},
        ).json()

    assert body["scheme"] == "https"
    assert body["origin"].startswith("https://")


def test_kid_rate_limit_stops_at_thirty_per_minute() -> None:
    principal = SimpleNamespace(session_id="session-rate")

    for _ in range(30):
        check_rate(principal)  # type: ignore[arg-type]

    with pytest.raises(ApiError) as error:
        check_rate(principal)  # type: ignore[arg-type]
    assert error.value.status_code == 429
    assert error.value.code == "RATE_LIMITED"
