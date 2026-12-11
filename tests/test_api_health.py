"""The API scaffold serves health and the production web build."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.api.main import create_app


def test_health_endpoint_reports_service(tmp_path: Path) -> None:
    client = TestClient(create_app(web_dist=tmp_path / "missing-web-build"))

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "bioglow-companion"
    assert response.json()["web"] == "not built"


def test_health_alias_is_available_for_probes(tmp_path: Path) -> None:
    client = TestClient(create_app(web_dist=tmp_path / "missing-web-build"))

    assert client.get("/health").json()["status"] == "ok"


def test_missing_web_build_has_a_clear_root_response(tmp_path: Path) -> None:
    client = TestClient(create_app(web_dist=tmp_path / "missing-web-build"))

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["web"] == "not built"


def test_production_build_serves_index_and_spa_routes(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text(
        "<!doctype html><title>BIOGLOW</title>", encoding="utf-8"
    )
    client = TestClient(create_app(web_dist=tmp_path))

    root = client.get("/")
    route = client.get("/today")

    assert root.status_code == 200
    assert "BIOGLOW" in root.text
    assert route.status_code == 200
    assert "BIOGLOW" in route.text


def test_static_assets_are_served_from_the_build(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<!doctype html>", encoding="utf-8")
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "app.js").write_text("console.log('bioglow')", encoding="utf-8")
    client = TestClient(create_app(web_dist=tmp_path))

    response = client.get("/assets/app.js")

    assert response.status_code == 200
    assert "bioglow" in response.text


def test_unknown_api_route_does_not_fall_back_to_the_spa(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<!doctype html>", encoding="utf-8")
    client = TestClient(create_app(web_dist=tmp_path))

    response = client.get("/api/not-a-route")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}
