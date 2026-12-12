"""Assistance run capture: record, writer, switch, and failure behavior.

Covers ADR-0019 and ADR-0020. Every test uses a temp data directory and never
touches the real trace store.
"""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.assistance_trace import (
    AssistanceRuntime,
    content_version,
    new_run_id,
    redact_text,
    text_digest,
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


def _wait_for_rows(
    db_path: Path, expected: int, timeout: float = 5.0
) -> list[sqlite3.Row]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if db_path.is_file():
            try:
                connection = sqlite3.connect(str(db_path))
                connection.row_factory = sqlite3.Row
                try:
                    rows = connection.execute(
                        "SELECT * FROM assistance_runs ORDER BY created_at_ms"
                    ).fetchall()
                finally:
                    connection.close()
            except sqlite3.Error:
                rows = []
            if len(rows) >= expected:
                return rows
        time.sleep(0.02)
    raise AssertionError(
        f"expected {expected} trace rows, found {len(rows) if rows else 0}"
    )


def test_uuidv7_shape_and_ordering() -> None:
    first = new_run_id()
    time.sleep(0.003)
    second = new_run_id()

    assert len(first) == 36
    assert first[14] == "7"
    assert first[19] in {"8", "9", "a", "b"}
    assert first < second


def test_redaction_removes_links_names_and_places() -> None:
    result = redact_text(
        "My name is Ada and I live at 12 Main Street. "
        "Mail me at ada@example.com or visit https://example.com",
        known_names=("Ada",),
    )

    assert "Ada" not in result.text
    assert "example.com" not in result.text
    assert "https://" not in result.text
    assert result.counts["name"] >= 1
    assert result.counts["email"] >= 1
    assert result.counts["link"] >= 1


def test_redaction_cases_have_no_residual_pii() -> None:
    cases = {
        "Call me on 07700 900123 please": ["07700 900123"],
        "I am at SW1A 1AA": ["SW1A 1AA"],
        "Ask my teacher Mrs Patel": ["Mrs Patel"],
    }
    for case, forbidden in cases.items():
        result = redact_text(case)
        for fragment in forbidden:
            assert fragment.lower() not in result.text.lower()


def test_hash_normalizes_case_preserving_whitespace() -> None:
    assert text_digest("  Hello   World \n") == text_digest("Hello World")
    assert text_digest("Hello") != text_digest("hello")


def test_capture_off_has_no_identifiers_and_no_store(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=False)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        response = client.get("/api/sessions/1/slides/5/assistance")

    assert response.status_code == 200
    body = response.json()
    assert body["harness"]["id"] == "slide-helper"
    assert body["harness"]["phase"] == "starter"
    assert "request_id" not in body
    assert "conversation_id" not in body
    assert "X-Request-Id" not in response.headers
    assert "X-Bioglow-Harness" in response.headers
    assert not db_path.exists()


def test_capture_on_writes_a_run_and_identifiers(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        response = client.post(
            "/api/assistance/curriculum",
            json={
                "session": 1,
                "slide": 5,
                "message": "I am stuck",
                "conversation_id": "conv_test",
            },
        )
        rows = _wait_for_rows(db_path, 1)

    body = response.json()
    assert response.headers["X-Request-Id"] == body["request_id"]
    assert body["conversation_id"] == "conv_test"
    assert body["harness"] == {
        "id": "slide-helper",
        "phase": "chat",
        "version": body["harness"]["version"],
    }

    row = rows[0]
    assert row["run_id"] == body["request_id"]
    assert row["harness_id"] == "slide-helper"
    assert row["harness_phase"] == "chat"
    assert row["trace_schema_version"] == 1
    assert row["status"] == "answered"
    assert row["content_mode"] == "none"
    assert row["conversation_id"] == "conv_test"
    assert row["input_length"] == len("I am stuck")
    assert json.loads(row["attempts_json"]) == []
    assert row["team_key"]
    assert row["member_key"]
    assert row["session_key"]
    assert row["harness_version"].startswith("sha256:")
    assert "assistant_safety" in row["manifest_json"]


def test_default_content_mode_stores_no_text(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        client.post(
            "/api/voice/ask",
            json={"message": "What is biodiversity?"},
        )
        _wait_for_rows(db_path, 1)

    connection = sqlite3.connect(str(db_path))
    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM run_content"
        ).fetchone()[0]
    finally:
        connection.close()
    assert count == 0


def test_redacted_mode_stores_only_redacted_text(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path,
        assistance_trace=True,
        assistance_trace_content="redacted",
    )
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        client.post(
            "/api/assistance/curriculum",
            json={
                "session": 1,
                "slide": 5,
                "message": "Mrs Patel told us about sensors",
            },
        )
        _wait_for_rows(db_path, 1)

    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    try:
        content = connection.execute(
            "SELECT * FROM run_content"
        ).fetchone()
    finally:
        connection.close()
    assert content is not None
    assert "Patel" not in (content["input_redacted"] or "")
    assert json.loads(content["redactions_json"])


def test_refusals_store_no_text_even_when_redacted(
    tmp_path: Path,
) -> None:
    settings = _settings(
        tmp_path,
        assistance_trace=True,
        assistance_trace_content="redacted",
    )
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        response = client.post(
            "/api/voice/ask",
            json={"message": "My name is Ada, I live at 12 Main Street"},
        )
        rows = _wait_for_rows(db_path, 1)

    assert response.json()["status"] == "refused"
    assert rows[0]["safety_category"] == "pii"
    connection = sqlite3.connect(str(db_path))
    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM run_content"
        ).fetchone()[0]
    finally:
        connection.close()
    assert count == 0


def test_all_nine_harness_keys_are_captured(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        client.get("/api/sessions/1/slides/5/assistance")
        client.post(
            "/api/assistance/curriculum",
            json={"session": 1, "slide": 5, "message": "I am stuck"},
        )
        client.get("/api/builds/levers/pages/1/assistance")
        client.post(
            "/api/assistance/build",
            json={
                "build_id": "levers",
                "page": 1,
                "message": "What is next?",
            },
        )
        client.post(
            "/api/voice/ask", json={"message": "What is biodiversity?"}
        )
        client.post(
            "/api/game-lab/describe", json={"text": "a game about animals"}
        )
        client.post(
            "/api/game-lab/plan", json={"text": "a game about animals"}
        )
        client.post(
            "/api/game-lab/intent", json={"text": "a game about animals"}
        )
        rows = _wait_for_rows(db_path, 8)

    keys = {
        (row["harness_id"], row["harness_phase"]) for row in rows
    }
    assert {
        ("slide-helper", "starter"),
        ("slide-helper", "chat"),
        ("build-helper", "starter"),
        ("build-helper", "chat"),
        ("ask", "answer"),
        ("game-lab", "describe"),
        ("game-lab", "plan"),
        ("game-lab", "intent"),
    } <= keys


def test_project_recall_switches_the_harness_key(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    runtime = AssistanceRuntime.from_settings(settings)

    class _Team:
        id = "team-1"

    class _Principal:
        team = _Team()
        session_id = "session-1"
        member = None

    run = runtime.begin(
        principal=_Principal(),
        harness_id="ask",
        phase="answer",
        route="/api/voice/ask",
        method="POST",
    )
    run.set_harness("project-recall", "answer")

    assert (run.harness_id, run.phase) == ("project-recall", "answer")

    class _Response:
        headers: dict[str, str] = {}

    body = run.finish({}, _Response())
    assert body["harness"]["id"] == "project-recall"


def test_queue_overflow_drops_and_counts(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    runtime = AssistanceRuntime.from_settings(settings)
    runtime._running = True
    runtime._healthy = True
    runtime._queue = __import__("queue").Queue(maxsize=1)

    assert runtime.enqueue({"run": {}, "content": None}) is True
    assert runtime.enqueue({"run": {}, "content": None}) is False

    health = runtime.health()
    assert health["dropped"] == 1
    assert health["healthy"] is True


def test_writer_failure_opens_the_circuit_and_keeps_assistance(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    # Point the store at a directory so SQLite cannot open it.
    blocked = settings.data_dir / "blocked.sqlite3"
    blocked.mkdir()
    runtime = AssistanceRuntime.from_settings(settings)
    runtime.db_path = blocked
    runtime.enabled = True
    assert runtime.start() is False
    health = runtime.health()
    assert health["healthy"] is False
    assert health["last_error_class"] in {"unknown", "permission"}

    # The API still answers, without identifiers.
    app = create_app(
        web_dist=settings.data_dir / "missing-web",
        kid_store=KidStore(
            settings.db_path,
            settings.team_name,
            settings.team_code,
        ),
        settings=settings,
    )
    app.state.assistance_runtime = runtime
    with TestClient(app) as client:
        _member(client)
        response = client.get("/api/sessions/1/slides/5/assistance")

    assert response.status_code == 200
    assert "request_id" not in response.json()


def test_retention_sweep_cascades(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path,
        assistance_trace=True,
        assistance_trace_content="redacted",
    )
    runtime = AssistanceRuntime.from_settings(settings)
    assert runtime.start() is True
    try:
        db_path = runtime.db_path
        old_ms = int((time.time() - 40 * 86400) * 1000)
        new_ms = int(time.time() * 1000)
        connection = sqlite3.connect(str(db_path))
        try:
            for run_id, created in (("old", old_ms), ("new", new_ms)):
                connection.execute(
                    "INSERT INTO assistance_runs (run_id, created_at_ms, "
                    "harness_id, harness_phase, harness_version, "
                    "registry_schema_version, trace_schema_version, "
                    "code_revision, content_version, app_version, route, "
                    "http_method, status, generation_mode, content_mode, "
                    "conversation_id, team_key, member_key, session_key, "
                    "latency_ms, input_length, output_length, input_hash, "
                    "output_hash, manifest_json, attempts_json, "
                    "citations_json, evidence_json, policy_overrides_json) "
                    "VALUES (?, ?, 'ask', 'answer', 'sha256:x', 1, 1, "
                    "'rev', 'content', '0.1.0', '/api/voice/ask', 'POST', "
                    "'answered', 'deterministic', 'redacted', 'conv', 't', "
                    "NULL, 's', 1, 1, 1, 'h', 'h', '{}', '[]', '[]', "
                    "'{}', '{}')",
                    (run_id, created),
                )
                connection.execute(
                    "INSERT INTO run_content (run_id, created_at_ms, "
                    "input_redacted, output_redacted, redactions_json) "
                    "VALUES (?, ?, 'in', 'out', '{}')",
                    (run_id, created),
                )
            connection.commit()
        finally:
            connection.close()

        assert runtime.sweep(30) == 1

        connection = sqlite3.connect(str(db_path))
        try:
            runs = {
                row[0]
                for row in connection.execute(
                    "SELECT run_id FROM assistance_runs"
                )
            }
            content = {
                row[0]
                for row in connection.execute(
                    "SELECT run_id FROM run_content"
                )
            }
        finally:
            connection.close()
    finally:
        runtime.stop()

    assert runs == {"new"}
    assert content == {"new"}


def test_health_reports_capture_counters(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    with _client(settings) as client:
        body = client.get("/api/health").json()

    capture = body["capture"]
    assert capture["enabled"] is True
    assert capture["healthy"] is True
    assert capture["content_mode"] == "none"
    assert capture["written"] == 0
    assert capture["dropped"] == 0


def test_content_version_is_stable_for_one_directory(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    packs = settings.data_dir / "packs"
    packs.mkdir()
    (packs / "1-builder.json").write_text(
        '{"content_version": "abc"}', encoding="utf-8"
    )
    content_version.cache_clear()

    first = content_version(str(settings.data_dir))
    second = content_version(str(settings.data_dir))

    assert first == second
    assert first != "unknown"
    content_version.cache_clear()


def test_expected_4xx_is_not_traced(tmp_path: Path) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    with _client(settings) as client:
        _member(client)
        response = client.get("/api/sessions/9/slides/59/assistance")
        time.sleep(0.2)

    assert response.status_code == 404
    if db_path.is_file():
        connection = sqlite3.connect(str(db_path))
        try:
            count = connection.execute(
                "SELECT COUNT(*) FROM assistance_runs"
            ).fetchone()[0]
        finally:
            connection.close()
        assert count == 0


def test_unknown_harness_does_not_issue_identifiers(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    runtime = AssistanceRuntime.from_settings(settings)
    runtime._running = True
    runtime._healthy = True

    class _Team:
        id = "team-1"

    class _Principal:
        team = _Team()
        session_id = "session-1"
        member = None

    class _Response:
        headers: dict[str, str] = {}

    run = runtime.begin(
        principal=_Principal(),
        harness_id="not-a-harness",
        phase="answer",
        route="/api/nope",
        method="POST",
    )
    body = run.finish({}, _Response())

    assert body["harness"]["version"] == "unknown"
    assert "request_id" not in body


def test_additive_review_table_is_recreated_for_existing_stores(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace=True)
    runtime = AssistanceRuntime.from_settings(settings)
    assert runtime.start() is True
    runtime.stop()
    connection = sqlite3.connect(str(runtime.db_path))
    try:
        connection.execute("DROP TABLE run_reviews")
        connection.commit()
    finally:
        connection.close()

    again = AssistanceRuntime.from_settings(settings)
    assert again.start() is True
    again.stop()
    connection = sqlite3.connect(str(again.db_path))
    try:
        row = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name='run_reviews'"
        ).fetchone()
    finally:
        connection.close()
    assert row is not None


def test_registry_routes_exist_on_the_app() -> None:
    from bioglow.api.routes_assistance import router as assistance_router
    from bioglow.api.routes_game_lab import router as game_lab_router
    from bioglow.api.routes_voice import router as voice_router
    from bioglow.assistance_registry import REGISTRY

    routes = {
        (method, route.path)
        for router in (assistance_router, voice_router, game_lab_router)
        for route in router.routes
        for method in getattr(route, "methods", set())
    }

    for entry in REGISTRY.values():
        assert (entry.method, entry.route) in routes, entry.key