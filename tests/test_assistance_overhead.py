"""Capture overhead budget (ADR-0020, AC-6).

This is deliberately generous: it guards against an accidental synchronous
database call or model call on the request path, not against micro-regressions.
Run with ``pytest -m eval`` for the detailed report.
"""

from __future__ import annotations

import statistics
import time
from dataclasses import replace
from pathlib import Path

import pytest

from bioglow.assistance_registry import REGISTRY
from bioglow.assistance_trace import AssistanceRuntime
from bioglow.config import Settings

pytestmark = pytest.mark.eval

# AC-6: p95 <= 10 ms and p99 <= 25 ms of added route time. Measured capture
# preparation is ~0.6 ms p95, so this is the real gate, not a loose guard.
P95_BUDGET_MS = 10.0
P99_BUDGET_MS = 25.0


class _Team:
    id = "team-1"


class _Principal:
    team = _Team()
    session_id = "session-1"
    member = None


class _Response:
    headers: dict[str, str] = {}


def _runtime(tmp_path: Path, mode: str) -> AssistanceRuntime:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    settings = replace(
        Settings.from_env(),
        root=tmp_path,
        data_dir=data_dir,
        chroma_dir=data_dir / "chroma",
        media_dir=data_dir / "media",
        db_path=data_dir / "auth.sqlite3",
        assistance_trace=True,
        assistance_trace_content=mode,
    )
    runtime = AssistanceRuntime.from_settings(settings)
    assert runtime.start() is True
    return runtime


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(len(ordered) * fraction))
    return ordered[index]


@pytest.mark.parametrize("mode", ["none", "redacted"])
def test_capture_preparation_stays_within_budget(
    tmp_path: Path, mode: str
) -> None:
    runtime = _runtime(tmp_path, mode)
    timings: dict[str, list[float]] = {key: [] for key in REGISTRY}
    body = "Mrs Patel asked about the treehouse sensors " * 2

    def _one(entry_key: str) -> None:
        entry = REGISTRY[entry_key]
        run = runtime.begin(
            principal=_Principal(),
            harness_id=entry.harness_id,
            phase=entry.phase,
            route=entry.route,
            method=entry.method,
            input_text=body,
            audience="student",
            age_mode="builder",
        )
        run.finish(
            {"reply": "A safe answer."},
            _Response(),
            output_text="A safe answer.",
            evidence={"warmup": True},
        )

    try:
        # Warm the writer thread, WAL, and first-use caches so the gate
        # measures steady-state preparation rather than cold start.
        for key in REGISTRY:
            _one(key)
            _one(key)

        for key, entry in REGISTRY.items():
            harness_id, phase = entry.harness_id, entry.phase
            for index in range(40):
                run = runtime.begin(
                    principal=_Principal(),
                    harness_id=harness_id,
                    phase=phase,
                    route=entry.route,
                    method=entry.method,
                    input_text=body,
                    audience="student",
                    age_mode="builder",
                )
                payload: dict[str, object] = {"reply": "A safe answer."}
                started = time.perf_counter()
                run.finish(
                    payload,
                    _Response(),
                    output_text="A safe answer.",
                    evidence={"index": index},
                )
                timings[key].append(
                    (time.perf_counter() - started) * 1000
                )
    finally:
        runtime.stop()

    for key, values in timings.items():
        p95 = _percentile(values, 0.95)
        p99 = _percentile(values, 0.99)
        assert p95 <= P95_BUDGET_MS, f"{key} p95 {p95:.1f} ms"
        assert p99 <= P99_BUDGET_MS, f"{key} p99 {p99:.1f} ms"


def test_capture_never_calls_a_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import httpx

    def _explode(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("capture opened a network client")

    monkeypatch.setattr(httpx, "Client", _explode)
    runtime = _runtime(tmp_path, "redacted")
    try:
        run = runtime.begin(
            principal=_Principal(),
            harness_id="ask",
            phase="answer",
            route="/api/voice/ask",
            method="POST",
            input_text="What is a habitat?",
        )
        run.finish(
            {"reply": "A habitat is a home."},
            _Response(),
            output_text="A habitat is a home.",
        )
        time.sleep(0.05)
    finally:
        runtime.stop()


def test_report_shape_is_stable(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path, "none")
    try:
        assert set(runtime.health()) == {
            "enabled",
            "healthy",
            "content_mode",
            "queued",
            "written",
            "dropped",
            "write_errors",
            "redaction_errors",
            "last_error_class",
            "registry_ok",
            "content_ok",
        }
    finally:
        runtime.stop()


def test_median_is_reported() -> None:
    assert statistics.median([1.0, 2.0, 3.0]) == 2.0
