"""Operational pulse: shape, warnings, history, and the coach endpoint."""

from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.config import Settings
from bioglow.ops_pulse import (
    PulsePaths,
    compute_pulse,
    history,
)
from bioglow.safety_log import record_event


class FakeRuntime:
    def __init__(self, **overrides: object) -> None:
        self._health: dict[str, object] = {
            "enabled": True,
            "healthy": True,
            "content_mode": "none",
            "queued": 0,
            "written": 5,
            "dropped": 0,
            "write_errors": 0,
            "redaction_errors": 0,
            "last_error_class": None,
            "registry_ok": True,
            "content_ok": True,
        }
        self._health.update(overrides)

    def health(self) -> dict[str, object]:
        return dict(self._health)


def _settings(tmp_path: Path, **overrides: object) -> Settings:
    data_dir = tmp_path / "data"
    data_dir.mkdir(exist_ok=True)
    base = replace(
        Settings.from_env(),
        root=tmp_path,
        data_dir=data_dir,
        chroma_dir=data_dir / "chroma",
        media_dir=data_dir / "media",
        db_path=data_dir / "bioglow.sqlite3",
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


def test_pulse_has_stable_sections_and_records_history(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    runtime = FakeRuntime()
    now = int(time.time() * 1000)

    first = compute_pulse(settings, runtime, now_ms=now, record=True)
    second = compute_pulse(settings, runtime, now_ms=now + 1000, record=True)

    assert set(first) == {
        "schema_version",
        "generated_at",
        "app",
        "capture",
        "storage",
        "safety",
        "evaluation",
        "ingest",
        "warnings",
    }
    assert first["schema_version"] == 1
    assert first["capture"]["written"] == 5
    assert first["storage"]["data_dir"] == str(settings.data_dir)
    assert first["capture"]["deltas"]["written"] is None

    paths = PulsePaths.from_settings(settings)
    assert paths.pulse.is_file()
    assert paths.state.is_file()
    entries = history(paths)
    assert len(entries) == 2

    assert second["capture"]["deltas"]["written"] == 0


def test_writer_failure_and_urgent_safety_are_warnings(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    record_event(
        settings.data_dir / "safety-events.sqlite3",
        severity="urgent",
        category="unsafe",
    )
    pulse = compute_pulse(
        settings,
        FakeRuntime(healthy=False, last_error_class="disk_full"),
    )

    codes = {warning["code"] for warning in pulse["warnings"]}
    assert "writer_unhealthy" in codes
    assert "urgent_safety" in codes
    assert pulse["safety"]["counts"]["urgent_unacknowledged"] == 1


def test_red_evaluation_gate_and_dropped_delta_are_warnings(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    reports = settings.data_dir / "reports"
    reports.mkdir(parents=True)
    (reports / "eval-20260101T000000Z.json").write_text(
        json.dumps(
            {"generated_at": "2026-01-01T00:00:00+00:00", "gate": {"passed": False}}
        ),
        encoding="utf-8",
    )
    paths = PulsePaths.from_settings(settings)
    paths.status_dir.mkdir(parents=True)
    paths.state.write_text(
        json.dumps({"counters": {"written": 5, "dropped": 0}}),
        encoding="utf-8",
    )

    pulse = compute_pulse(settings, FakeRuntime(dropped=3))

    codes = {warning["code"] for warning in pulse["warnings"]}
    assert "eval_gate_red" in codes
    assert "dropped_delta" in codes
    assert pulse["evaluation"]["passed"] is False
    assert pulse["capture"]["deltas"]["dropped"] == 3


def test_pulse_endpoint_is_coach_only(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        assert client.get("/api/coach/pulse").status_code == 403
        client.post("/api/coach/login", json={"pin": "coach-me"})
        pulse = client.get("/api/coach/pulse")
        history_response = client.get("/api/coach/pulse/history")

    assert pulse.status_code == 200
    body = pulse.json()
    assert body["capture"]["enabled"] is False
    assert "warnings" in body
    assert history_response.status_code == 200
    assert "entries" in history_response.json()


def test_history_ignores_old_lines(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    paths = PulsePaths.from_settings(settings)
    paths.status_dir.mkdir(parents=True)
    old = "2020-01-01T00:00:00+00:00"
    paths.history.write_text(
        json.dumps({"generated_at": old}) + "\n", encoding="utf-8"
    )

    compute_pulse(settings, FakeRuntime(), record=True)

    entries = history(paths)
    assert len(entries) == 1
    assert entries[0]["generated_at"] != old
