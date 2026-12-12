"""Replay smoke over the checked-in synthetic trace (ADR-0026).

Three cases spanning slide, Ask, and Game Lab. The fixture supplies ids,
timestamps, versions, hashes, and redacted text; nothing is generated at run
time and no real child text is used.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from bioglow.assistance_export import (
    ExportError,
    build_dataset,
    replay_dataset,
    verify_dataset,
)
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.config import Settings

pytestmark = pytest.mark.eval

FIXTURE = Path(__file__).parent / "fixtures" / "assistance-trace-sample.json"
EXPECTED_KEYS = {"slide-helper:chat", "ask:answer", "game-lab:plan"}


def _settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return replace(
        Settings.from_env(),
        root=tmp_path,
        data_dir=data_dir,
        chroma_dir=data_dir / "chroma",
        media_dir=data_dir / "media",
        db_path=data_dir / "auth.sqlite3",
        assistance_trace=True,
        assistance_trace_content="redacted",
        chat_retention_days=30,
    )


def _materialize(settings: Settings, fixture: dict[str, object]) -> Path:
    """Create the schema, then insert the fixture rows verbatim."""
    runtime = AssistanceRuntime.from_settings(settings)
    assert runtime.start() is True
    runtime.stop()
    db_path = settings.data_dir / "assistance-traces.sqlite3"
    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        for run in fixture["runs"]:  # type: ignore[union-attr]
            connection.execute(
                "INSERT INTO assistance_runs (run_id, created_at_ms, "
                "harness_id, harness_phase, harness_version, "
                "registry_schema_version, trace_schema_version, "
                "code_revision, content_version, app_version, route, "
                "http_method, status, generation_mode, content_mode, "
                "conversation_id, team_key, member_key, session_key, "
                "latency_ms, input_length, output_length, input_hash, "
                "output_hash, confidence, manifest_json, attempts_json, "
                "citations_json, evidence_json, policy_overrides_json) "
                "VALUES (?, ?, ?, ?, ?, 1, 1, 'fixture-rev', 'fixture-c1', "
                "'0.1.0', ?, ?, ?, ?, 'redacted', 'conv', 'team', NULL, "
                "'session', ?, 10, 20, ?, ?, 0.9, '{}', '[]', ?, '{}', '{}')",
                (
                    run["run_id"],
                    run["created_at_ms"],
                    run["harness_id"],
                    run["harness_phase"],
                    run["harness_version"],
                    run["route"],
                    run["http_method"],
                    run["status"],
                    run["generation_mode"],
                    run["latency_ms"],
                    run["input_hash"],
                    run["output_hash"],
                    run["citations_json"],
                ),
            )
            connection.execute(
                "INSERT INTO run_content (run_id, created_at_ms, "
                "input_redacted, output_redacted, redactions_json) "
                "VALUES (?, ?, ?, ?, '{}')",
                (
                    run["run_id"],
                    run["created_at_ms"],
                    run["input_redacted"],
                    run["output_redacted"],
                ),
            )
        connection.commit()
    finally:
        connection.close()
    return db_path


def _export(tmp_path: Path) -> Path:
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    settings = _settings(tmp_path)
    db_path = _materialize(settings, fixture)
    result = build_dataset(
        db_path,
        output_root=tmp_path / "datasets",
        retention_days=30,
        now_ms=int(fixture["anchor_ms"]) + 60_000,
    )
    return result.directory


def test_fixture_replays_three_surfaces(tmp_path: Path) -> None:
    directory = _export(tmp_path)

    report = replay_dataset(
        directory, report_root=tmp_path / "reports", write=False
    )

    assert report["record_count"] == 3
    assert report["counts"]["fail"] == 0
    assert report["counts"]["error"] == 0
    assert {item["harness"] for item in report["results"]} == EXPECTED_KEYS
    for item in report["results"]:
        assert item["outcome"] == "needs_review"
        assert item["version_drift"] is False


def test_fixture_replay_is_deterministic(tmp_path: Path) -> None:
    directory = _export(tmp_path)

    first = replay_dataset(directory, write=False)
    second = replay_dataset(directory, write=False)

    assert first["counts"] == second["counts"]
    assert [item["fingerprint"] for item in first["results"]] == [
        item["fingerprint"] for item in second["results"]
    ]
    assert first["dataset_hash"] == second["dataset_hash"]


def test_fixture_verifies_and_detects_tampering(tmp_path: Path) -> None:
    directory = _export(tmp_path)
    verified = verify_dataset(directory)
    assert verified["manifest"]["record_count"] == 3
    assert verified["manifest"]["contains_content"] == "redacted"

    runs = directory / "runs.jsonl"
    original = runs.read_bytes()
    runs.write_bytes(original.replace(b"habitat", b"habitaT", 1))
    with pytest.raises(ExportError):
        verify_dataset(directory)

    runs.write_bytes(original)
    verify_dataset(directory)
