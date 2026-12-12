"""Coach trace inspector backend: queue, detail, review, deletion (ADR-0024)."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.assistance_trace import AssistanceRuntime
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
        chat_retention_days=30,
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
    assert (
        client.post(
            "/api/coach/login", json={"pin": "246810"}
        ).status_code
        == 200
    )
    return client


_INSERT = (
    "INSERT INTO assistance_runs (run_id, created_at_ms, harness_id, "
    "harness_phase, harness_version, registry_schema_version, "
    "trace_schema_version, code_revision, content_version, app_version, "
    "route, http_method, status, generation_mode, content_mode, "
    "conversation_id, team_key, member_key, session_key, latency_ms, "
    "input_length, output_length, input_hash, output_hash, confidence, "
    "fallback_reason, review_state, manifest_json, attempts_json, "
    "citations_json, evidence_json, policy_overrides_json) "
    "VALUES (?, ?, ?, ?, 'sha256:x', 1, 1, 'rev', 'content', '0.1.0', "
    "'/api/voice/ask', 'POST', ?, 'deterministic', 'none', 'conv', 'team', "
    "NULL, 'session', ?, 4, 4, 'h', 'h', ?, ?, ?, '{}', '[]', '[]', '{}', "
    "'{}')"
)


def _insert(
    db_path: Path,
    *,
    run_id: str,
    created_at_ms: int | None = None,
    harness_id: str = "ask",
    phase: str = "answer",
    status: str = "answered",
    latency_ms: int = 100,
    confidence: float | None = 0.8,
    fallback_reason: str | None = None,
    review_state: str = "none",
) -> None:
    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        connection.execute(
            _INSERT,
            (
                run_id,
                created_at_ms or int(time.time() * 1000),
                harness_id,
                phase,
                status,
                latency_ms,
                confidence,
                fallback_reason,
                review_state,
            ),
        )
        connection.commit()
    finally:
        connection.close()


def _seed(settings: Settings, rows: list[dict[str, object]]) -> Path:
    runtime = AssistanceRuntime.from_settings(
        replace(settings, assistance_trace=True)
    )
    assert runtime.start() is True
    runtime.stop()
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    for row in rows:
        _insert(db_path, **row)  # type: ignore[arg-type]
    return db_path


def test_inspector_requires_the_coach_cookie(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        assert client.get("/api/coach/traces").status_code == 403
        entered = client.post(
            "/api/enter", json={"team_code": "TEAM1234"}
        ).json()
        client.post(
            "/api/select-member",
            json={"member_id": entered["avatars"][0]["id"]},
        )
        assert client.get("/api/coach/traces").status_code == 403


def test_empty_store_is_an_empty_state(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        body = client.get("/api/coach/traces").json()

    assert body["runs"] == []
    assert body["next_cursor"] is None
    assert body["summary"]["runs"] == 0
    assert body["queue_depth"] == 0


def test_queue_orders_by_severity_then_age(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    now = int(time.time() * 1000)
    _seed(
        settings,
        [
            dict(run_id="run-down", created_at_ms=now - 5000,
                 review_state="queued"),
            dict(run_id="run-error", created_at_ms=now - 4000,
                 status="error", review_state="queued"),
            dict(run_id="run-fallback", created_at_ms=now - 3000,
                 fallback_reason="provider_error",
                 review_state="queued"),
            dict(run_id="run-quiet", created_at_ms=now - 2000,
                 review_state="none"),
        ],
    )
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute(
            "INSERT INTO assistance_feedback (run_id, source, value, "
            "created_at_ms) VALUES ('run-down', 'child', 0, ?)",
            (now,),
        )
        connection.commit()
    finally:
        connection.close()

    with _client(settings) as client:
        _coach(client)
        body = client.get(
            "/api/coach/traces", params={"view": "queue"}
        ).json()

    ids = [run["run_id"] for run in body["runs"]]
    assert ids == ["run-error", "run-fallback", "run-down"]
    assert body["queue_depth"] == 3
    assert body["runs"][2]["thumb"] == "down"


def test_all_runs_is_newest_first_with_summary(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    now = int(time.time() * 1000)
    _seed(
        settings,
        [
            dict(run_id="older", created_at_ms=now - 3000, latency_ms=100),
            dict(run_id="newer", created_at_ms=now - 1000, latency_ms=300),
        ],
    )

    with _client(settings) as client:
        _coach(client)
        body = client.get(
            "/api/coach/traces", params={"view": "all"}
        ).json()

    assert [run["run_id"] for run in body["runs"]] == ["newer", "older"]
    summary = body["summary"]
    assert summary["runs"] == 2
    assert summary["latency_ms"]["p50"] in {100, 300}
    assert summary["errors"] == 0


def test_filters_apply_to_list_and_summary(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    now = int(time.time() * 1000)
    _seed(
        settings,
        [
            dict(run_id="ask-1", created_at_ms=now - 2000),
            dict(run_id="game-1", created_at_ms=now - 1000,
                 harness_id="game-lab", phase="plan"),
            dict(run_id="err-1", created_at_ms=now - 500,
                 status="error"),
        ],
    )

    with _client(settings) as client:
        _coach(client)
        body = client.get(
            "/api/coach/traces",
            params={"view": "all", "harness": "game-lab"},
        ).json()

    assert [run["run_id"] for run in body["runs"]] == ["game-1"]
    assert body["summary"]["runs"] == 1


def test_cursor_paginates_fifty_rows(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    now = int(time.time() * 1000)
    _seed(
        settings,
        [
            dict(run_id=f"run-{index:03d}", created_at_ms=now - index * 10)
            for index in range(55)
        ],
    )

    with _client(settings) as client:
        _coach(client)
        first = client.get(
            "/api/coach/traces", params={"view": "all"}
        ).json()
        assert len(first["runs"]) == 50
        assert first["next_cursor"]
        second = client.get(
            "/api/coach/traces",
            params={"view": "all", "cursor": first["next_cursor"]},
        ).json()

    assert len(second["runs"]) == 5
    assert second["next_cursor"] is None
    assert not set(run["run_id"] for run in first["runs"]) & set(
        run["run_id"] for run in second["runs"]
    )


def test_detail_includes_content_feedback_and_reviews(
    tmp_path: Path,
) -> None:
    settings = _settings(
        tmp_path, assistance_trace_content="redacted"
    )
    db_path = _seed(settings, [dict(run_id="run-detail")])
    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        connection.execute(
            "INSERT INTO run_content (run_id, created_at_ms, "
            "input_redacted, output_redacted, redactions_json) "
            "VALUES ('run-detail', ?, '[name] asked', 'Answer', '{}')",
            (int(time.time() * 1000),),
        )
        connection.execute(
            "INSERT INTO assistance_feedback (run_id, source, value, "
            "created_at_ms) VALUES ('run-detail', 'child', 1, ?)",
            (int(time.time() * 1000),),
        )
        connection.commit()
    finally:
        connection.close()

    with _client(settings) as client:
        _coach(client)
        body = client.get("/api/coach/traces/run-detail").json()

    assert body["content"]["input"] == "[name] asked"
    assert body["feedback"][0]["value"] == "up"
    assert body["reviews"] == []


def test_detail_rejects_kid_sessions_and_missing_runs(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        entered = client.post(
            "/api/enter", json={"team_code": "TEAM1234"}
        ).json()
        client.post(
            "/api/select-member",
            json={"member_id": entered["avatars"][0]["id"]},
        )
        assert (
            client.get("/api/coach/traces/anything").status_code == 403
        )

    with _client(settings) as client:
        _coach(client)
        assert (
            client.get("/api/coach/traces/anything").status_code == 404
        )


def test_review_save_sets_reviewed(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _seed(settings, [dict(run_id="run-review")])

    with _client(settings) as client:
        _coach(client)
        response = client.put(
            "/api/coach/traces/run-review/review",
            json={
                "action": "save",
                "accuracy": 2,
                "relevancy": 1,
                "reason": "citation",
            },
        )
        assert response.status_code == 200
        body = client.get("/api/coach/traces/run-review").json()

    assert body["review_state"] == "reviewed"
    review = body["reviews"][0]
    assert review["accuracy"] == 2
    assert review["relevancy"] == 1
    assert review["reason"] == "citation"
    assert review["rubric_version"] == 1


def test_skip_requires_a_reason(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _seed(settings, [dict(run_id="run-skip")])

    with _client(settings) as client:
        _coach(client)
        missing = client.put(
            "/api/coach/traces/run-skip/review",
            json={"action": "skip"},
        )
        saved = client.put(
            "/api/coach/traces/run-skip/review",
            json={"action": "skip", "reason": "tone"},
        )

    assert missing.status_code == 422
    assert saved.status_code == 200
    assert saved.json()["review_state"] == "skipped"


def test_invalid_review_values_are_rejected(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _seed(settings, [dict(run_id="run-bad")])

    with _client(settings) as client:
        _coach(client)
        bad_score = client.put(
            "/api/coach/traces/run-bad/review",
            json={"action": "save", "accuracy": 5},
        )
        bad_reason = client.put(
            "/api/coach/traces/run-bad/review",
            json={"action": "save", "reason": "vibes"},
        )

    assert bad_score.status_code == 422
    assert bad_reason.status_code == 422


def test_review_missing_run_returns_409(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with _client(settings) as client:
        _coach(client)
        response = client.put(
            "/api/coach/traces/gone/review",
            json={"action": "save", "accuracy": 1},
        )

    assert response.status_code == 409


def test_delete_run_returns_counts_and_cascades(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _seed(
        settings, [dict(run_id="run-del", review_state="reviewed")]
    )
    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        connection.execute(
            "INSERT INTO assistance_feedback (run_id, source, value, "
            "created_at_ms) VALUES ('run-del', 'child', 1, ?)",
            (int(time.time() * 1000),),
        )
        connection.execute(
            "INSERT INTO run_reviews (run_id, reviewer_kind, "
            "rubric_version, accuracy, relevancy, reason, created_at_ms, "
            "updated_at_ms) VALUES "
            "('run-del', 'coach', 1, 2, 2, NULL, 0, 0)"
        )
        connection.commit()
    finally:
        connection.close()

    with _client(settings) as client:
        _coach(client)
        response = client.delete("/api/coach/traces/run-del")
        again = client.delete("/api/coach/traces/run-del")

    assert response.status_code == 200
    assert response.json()["deleted"] == {
        "runs": 1,
        "feedback": 1,
        "reviews": 1,
    }
    assert again.status_code == 404


def test_bulk_delete_filter_and_all(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _seed(
        settings,
        [
            dict(run_id="ask-a"),
            dict(run_id="game-a", harness_id="game-lab", phase="plan"),
        ],
    )

    with _client(settings) as client:
        _coach(client)
        filtered = client.post(
            "/api/coach/traces/delete",
            json={"scope": "filter", "filters": {"harness": "game-lab"}},
        )
        unconfirmed = client.post(
            "/api/coach/traces/delete",
            json={"scope": "all"},
        )
        confirmed = client.post(
            "/api/coach/traces/delete",
            json={"scope": "all", "confirm": "DELETE"},
        )

    assert filtered.json()["deleted"]["runs"] == 1
    assert unconfirmed.status_code == 422
    assert confirmed.json()["deleted"]["runs"] == 1


def test_retention_hides_old_rows_in_the_query(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    now = int(time.time() * 1000)
    _seed(
        settings,
        [
            dict(run_id="old", created_at_ms=now - 40 * 86400000),
            dict(run_id="fresh", created_at_ms=now - 86400000),
        ],
    )

    with _client(settings) as client:
        _coach(client)
        body = client.get(
            "/api/coach/traces", params={"view": "all"}
        ).json()

    assert [run["run_id"] for run in body["runs"]] == ["fresh"]
    assert body["summary"]["runs"] == 1


def test_deletion_works_while_capture_is_off(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=False)
    _seed(settings, [dict(run_id="run-off")])

    with _client(settings) as client:
        _coach(client)
        response = client.post(
            "/api/coach/traces/delete",
            json={"scope": "all", "confirm": "DELETE"},
        )

    assert response.status_code == 200
    assert response.json()["deleted"]["runs"] == 1


def test_review_note_is_saved_and_returned(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _seed(settings, [dict(run_id="run-note")])

    with _client(settings) as client:
        _coach(client)
        saved = client.put(
            "/api/coach/traces/run-note/review",
            json={
                "action": "save",
                "accuracy": 1,
                "relevancy": 2,
                "reason": "tone",
                "note": "Too long for a five year old.",
            },
        )
        body = client.get("/api/coach/traces/run-note").json()

    assert saved.status_code == 200
    assert body["reviews"][0]["note"] == "Too long for a five year old."
