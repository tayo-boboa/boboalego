"""Dataset export and offline replay (ADR-0025)."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bioglow.api.auth import KidStore
from bioglow.api.main import create_app
from bioglow.assistance_export import (
    ExportError,
    build_dataset,
    list_datasets,
    prune_datasets,
    replay_dataset,
    verify_dataset,
)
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


_INSERT = (
    "INSERT INTO assistance_runs (run_id, created_at_ms, harness_id, "
    "harness_phase, harness_version, registry_schema_version, "
    "trace_schema_version, code_revision, content_version, app_version, "
    "route, http_method, status, generation_mode, content_mode, "
    "conversation_id, team_key, member_key, session_key, latency_ms, "
    "input_length, output_length, input_hash, output_hash, confidence, "
    "fallback_reason, review_state, manifest_json, attempts_json, "
    "citations_json, evidence_json, policy_overrides_json) "
    "VALUES (?, ?, ?, ?, 'sha256:version', 1, 1, 'rev', 'content', "
    "'0.1.0', '/api/voice/ask', 'POST', ?, 'deterministic', 'none', "
    "'conv', 'team', NULL, 'session', ?, 4, 4, ?, ?, 0.8, NULL, ?, "
    "'{}', '[]', '[]', '{}', '{}')"
)


def _db(settings: Settings) -> Path:
    runtime = AssistanceRuntime.from_settings(
        replace(settings, assistance_trace=True)
    )
    assert runtime.start() is True
    runtime.stop()
    return settings.data_dir / "assistance-traces.sqlite3"


def _insert(
    db_path: Path,
    *,
    run_id: str,
    created_at_ms: int | None = None,
    harness_id: str = "ask",
    phase: str = "answer",
    status: str = "answered",
    input_hash: str = "in-a",
    output_hash: str = "out-a",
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
                100,
                input_hash,
                output_hash,
                review_state,
            ),
        )
        connection.commit()
    finally:
        connection.close()


def _vote(db_path: Path, run_id: str, value: int) -> None:
    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute(
            "INSERT INTO assistance_feedback (run_id, source, value, "
            "created_at_ms) VALUES (?, 'child', ?, ?)",
            (run_id, value, int(time.time() * 1000)),
        )
        connection.commit()
    finally:
        connection.close()


def _review(db_path: Path, run_id: str) -> None:
    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute(
            "INSERT INTO run_reviews (run_id, reviewer_kind, "
            "rubric_version, accuracy, relevancy, reason, created_at_ms, "
            "updated_at_ms) VALUES (?, 'coach', 1, 2, 1, 'citation', 0, 0)",
            (run_id,),
        )
        connection.commit()
    finally:
        connection.close()


def test_export_dedupes_by_fingerprint_and_aggregates(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    now = int(time.time() * 1000)
    _insert(db_path, run_id="run-a1", created_at_ms=now - 3000)
    _insert(db_path, run_id="run-a2", created_at_ms=now - 2000)
    _insert(
        db_path,
        run_id="run-b1",
        created_at_ms=now - 1000,
        input_hash="in-b",
        output_hash="out-b",
    )
    _vote(db_path, "run-a1", 1)
    _vote(db_path, "run-a2", 0)
    _review(db_path, "run-a2")

    result = build_dataset(db_path, output_root=tmp_path / "sets")

    assert result.manifest["record_count"] == 2
    lines = (
        (result.directory / "runs.jsonl").read_text(encoding="utf-8")
        .splitlines()
    )
    records = [json.loads(line) for line in lines]
    record_a = next(
        record
        for record in records
        if record["harness"]["id"] == "ask"
        and record["occurrence"]["count"] == 2
    )
    assert record_a["feedback"] == {"up": 1, "down": 1, "none": 0}
    assert record_a["review"]["coach"]["accuracy"] == 2
    assert record_a["partition"] == "reviewed"
    assert record_a["identity"]["request_id"] in {"run-a1", "run-a2"}


def test_export_contains_no_forbidden_fields(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-clean")

    result = build_dataset(db_path, output_root=tmp_path / "sets")
    body = (result.directory / "runs.jsonl").read_text(encoding="utf-8")

    for forbidden in (
        "team_key",
        "member_key",
        "session_key",
        '"salt"',
        "api_key",
    ):
        assert forbidden not in body


def test_empty_store_cannot_export(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)

    with pytest.raises(ExportError):
        build_dataset(db_path, output_root=tmp_path / "sets")


def test_manifest_and_verification(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-manifest")

    result = build_dataset(db_path, output_root=tmp_path / "sets")
    manifest = json.loads(
        (result.directory / "manifest.json").read_text(encoding="utf-8")
    )

    assert manifest["schema_version"] == 1
    assert manifest["record_count"] == 1
    assert manifest["contains_content"] == "none"
    assert manifest["files"]["runs.jsonl"].startswith("sha256:")
    assert manifest["record_hash_root"].startswith("sha256:")
    verified = verify_dataset(result.directory)
    assert verified["manifest"]["record_count"] == 1


def test_redacted_content_is_flagged_and_included(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path, assistance_trace_content="redacted")
    db_path = _db(settings)
    _insert(db_path, run_id="run-content")
    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute(
            "INSERT INTO run_content (run_id, created_at_ms, "
            "input_redacted, output_redacted, redactions_json) "
            "VALUES ('run-content', ?, 'in', 'out', '{}')",
            (int(time.time() * 1000),),
        )
        connection.commit()
    finally:
        connection.close()

    result = build_dataset(db_path, output_root=tmp_path / "sets")
    record = json.loads(
        (result.directory / "runs.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )

    assert result.manifest["contains_content"] == "redacted"
    assert record["content"] == {
        "input_redacted": "in",
        "output_redacted": "out",
    }
    assert record["replayable"] is True


def test_tampering_is_detected(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-tamper")
    result = build_dataset(db_path, output_root=tmp_path / "sets")
    runs = result.directory / "runs.jsonl"

    original = runs.read_bytes()
    runs.write_bytes(original.replace(b"ask", b"aak", 1))
    with pytest.raises(ExportError):
        verify_dataset(result.directory)

    runs.write_bytes(original)
    verify_dataset(result.directory)


def test_reordered_lines_are_detected(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="one", input_hash="in-1", output_hash="out-1")
    _insert(db_path, run_id="two", input_hash="in-2", output_hash="out-2")
    result = build_dataset(db_path, output_root=tmp_path / "sets")
    runs = result.directory / "runs.jsonl"

    lines = runs.read_text(encoding="utf-8").splitlines()
    runs.write_text(
        "\n".join(reversed(lines)) + "\n", encoding="utf-8"
    )

    with pytest.raises(ExportError):
        verify_dataset(result.directory)


def test_replay_is_deterministic_and_structured(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-replay")
    result = build_dataset(db_path, output_root=tmp_path / "sets")

    first = replay_dataset(
        result.directory, report_root=tmp_path / "reports", write=False
    )
    second = replay_dataset(
        result.directory, report_root=tmp_path / "reports", write=False
    )

    assert first["counts"] == second["counts"]
    assert first["counts"]["fail"] == 0
    assert first["counts"]["needs_review"] == 1
    outcome = first["results"][0]
    assert outcome["outcome"] == "needs_review"
    assert outcome["detail"] == "no replay input (text not captured)"


def test_replay_flags_version_drift(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-drift")
    result = build_dataset(db_path, output_root=tmp_path / "sets")

    report = replay_dataset(
        result.directory,
        tested_versions={"ask:answer": "sha256:different"},
        write=False,
    )

    assert report["results"][0]["version_drift"] is True
    assert report["results"][0]["detail"] == "version drift"


def test_regression_case_matches_by_input_hash(
    tmp_path: Path,
) -> None:
    import hashlib

    settings = _settings(tmp_path)
    db_path = _db(settings)
    text = "What is a habitat?"
    digest = hashlib.sha256(
        " ".join(text.split()).encode("utf-8")
    ).hexdigest()
    _insert(
        db_path,
        run_id="run-case",
        input_hash=digest,
    )
    case_dir = tmp_path / "cases"
    case_dir.mkdir()
    (case_dir / "ask.json").write_text(
        json.dumps(
            {"cases": [{"case_id": "ask-001", "input": text}]}
        ),
        encoding="utf-8",
    )

    result = build_dataset(
        db_path, output_root=tmp_path / "sets", case_dir=case_dir
    )
    record = json.loads(
        (result.directory / "runs.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )

    assert record["partition"] == "regression"
    assert record["case_ids"] == ["ask-001"]


def test_list_and_prune(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-list", input_hash="in-list")
    root = tmp_path / "sets"
    result = build_dataset(db_path, output_root=root)

    entries = list_datasets(root)
    assert entries[0]["record_count"] == 1
    assert entries[0]["path"] == str(result.directory)

    with pytest.raises(ExportError):
        prune_datasets(root, older_than_days=0, confirm=False)

    old = time.time() - 10 * 86400
    os.utime(result.directory, (old, old))
    removed = prune_datasets(root, older_than_days=5, confirm=True)
    assert removed == [str(result.directory)]
    assert list_datasets(root) == []


def test_export_endpoint_is_coach_only(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-endpoint")

    with _client(settings) as client:
        assert (
            client.post("/api/coach/datasets/export").status_code == 403
        )
        client.post("/api/coach/login", json={"pin": "246810"})
        response = client.post("/api/coach/datasets/export")

    body = response.json()
    assert response.status_code == 200
    assert body["record_count"] == 1
    assert body["record_hash_root"].startswith("sha256:")
    assert Path(body["path"]).is_dir()


def test_export_filters_apply(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="ask-1", input_hash="in-ask")
    _insert(
        db_path,
        run_id="game-1",
        harness_id="game-lab",
        phase="plan",
        input_hash="in-game",
    )

    result = build_dataset(
        db_path,
        output_root=tmp_path / "sets",
        filters=__import__(
            "bioglow.coach_traces", fromlist=["TraceFilters"]
        ).TraceFilters(harness="game-lab"),
    )

    assert result.manifest["record_count"] == 1
    record = json.loads(
        (result.directory / "runs.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )
    assert record["harness"]["id"] == "game-lab"


def test_export_includes_redacted_notes(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    db_path = _db(settings)
    _insert(db_path, run_id="run-notes")
    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        connection.execute(
            "INSERT INTO assistance_feedback (run_id, source, value, note, "
            "created_at_ms) VALUES ('run-notes', 'child', 0, ?, ?)",
            (
                "Call my mum on 07700 900123 and my name is Ada",
                int(time.time() * 1000),
            ),
        )
        connection.execute(
            "INSERT INTO run_reviews (run_id, reviewer_kind, "
            "rubric_version, accuracy, relevancy, reason, note, "
            "created_at_ms, updated_at_ms) VALUES "
            "('run-notes', 'coach', 1, 1, 1, 'tone', ?, 0, 0)",
            ("My name is Sam and this is too long.",),
        )
        connection.commit()
    finally:
        connection.close()

    result = build_dataset(db_path, output_root=tmp_path / "sets")
    record = json.loads(
        (result.directory / "runs.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )

    child = record["notes"]["child"] or ""
    coach = record["notes"]["coach"] or ""
    assert "Ada" not in child
    assert "07700 900123" not in child
    assert "Sam" not in coach
    assert child and coach
