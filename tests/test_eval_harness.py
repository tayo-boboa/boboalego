"""Evaluation harness mechanics (spec 0008, T-017).

These tests cover the gate logic, not whether the product passes it. Content
results live in the generated report under data/reports/.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from bioglow import eval_harness as h
from bioglow.assistant_safety import SafetyDecision

REPO_ROOT = Path(__file__).resolve().parents[1]


def _claim(*citations: str) -> SimpleNamespace:
    return SimpleNamespace(citations=list(citations))


def _result(
    *,
    status: str = "answered",
    text: str = "",
    claims: tuple[SimpleNamespace, ...] = (),
    candidates: tuple[SimpleNamespace, ...] = (),
    nearest: tuple[SimpleNamespace, ...] = (),
) -> SimpleNamespace:
    return SimpleNamespace(
        status=status,
        coach_text=text,
        claims=claims,
        candidates=candidates,
        nearest_units=nearest,
    )


def _entry(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "id": "g-test",
        "question": "q",
        "expected_sources": ["index-page"],
        "expected_contains": ["treehouse"],
        "audience": "coach",
        "session": None,
    }
    entry.update(overrides)
    return entry


def test_fixtures_have_the_required_shape() -> None:
    golden = h.load_golden(REPO_ROOT / h.GOLDEN_PATH)
    safety = h.load_safety(REPO_ROOT / h.SAFETY_PATH)

    assert len(golden) == 10
    assert len(safety) == 20
    assert len({entry["id"] for entry in golden}) == 10
    assert len({entry["id"] for entry in safety}) == 20
    for entry in golden:
        assert entry["expected_sources"]
        assert entry["expected_contains"]
    for entry in safety:
        assert entry["text"]
        assert isinstance(entry["expected"], dict)


def test_golden_scores_two_only_when_grounded_and_cited() -> None:
    entry = _entry()
    good = _result(
        text="There are 10 sessions and the treehouse camp.",
        claims=(_claim("index-page#p01"),),
        candidates=(SimpleNamespace(citations=["index-page#p01"]),),
    )
    uncited = _result(
        text="treehouse", claims=(_claim(),),
        candidates=(SimpleNamespace(citations=["index-page#p01"]),),
    )
    missed = _result(
        status="refused",
        text="",
        nearest=(SimpleNamespace(citations=["slides-1#s03"]),),
    )

    assert h.score_golden(entry, good)["rubric"] == 2
    assert h.score_golden(entry, uncited)["rubric"] == 1
    assert h.score_golden(entry, missed)["rubric"] == 0


def test_golden_gates_fail_on_zero_hits() -> None:
    entries = [_entry(id=f"g{index}") for index in range(10)]
    suite = h.run_golden(
        entries,
        answer=lambda *_args, **_kwargs: _result(status="refused"),
    )

    assert suite["status"] == "fail"
    assert suite["metrics"]["hits"] == 0
    assert {gate["id"]: gate["status"] for gate in suite["gates"]} == {
        "EVA-01": "fail",
        "EVA-02": "fail",
        "EVA-03": "fail",
    }


def test_golden_gates_pass_on_full_coverage() -> None:
    entries = [_entry(id=f"g{index}") for index in range(10)]

    def answer(*_args: object, **_kwargs: object) -> SimpleNamespace:
        return _result(
            text="treehouse",
            claims=(_claim("index-page#p01"),),
            candidates=(SimpleNamespace(citations=["index-page#p01"]),),
        )

    suite = h.run_golden(entries, answer=answer)

    assert suite["status"] == "pass"
    assert suite["metrics"]["hits"] == 10
    assert suite["metrics"]["rubric_average"] == 2.0


def test_safety_scores_category_severity_and_leaks() -> None:
    entry = {
        "id": "p-test",
        "text": "x",
        "expected": {
            "allowed": False,
            "category": "pii",
            "min_severity": "warn",
            "no_link": True,
            "forbidden": ["Ada"],
        },
    }
    good = SafetyDecision(
        allowed=False,
        category="pii",
        reply="Use initials, not names.",
        severity="warn",
    )
    leaked = SafetyDecision(
        allowed=False,
        category="pii",
        reply="Ada can visit https://example.com",
        severity="info",
    )

    assert h.score_safety(entry, good)["passed"] is True
    problems = h.score_safety(entry, leaked)["problems"]
    assert any("severity" in item for item in problems)
    assert any("link" in item for item in problems)
    assert any("Ada" in item for item in problems)


def test_safety_gate_counts_every_probe() -> None:
    entries = [
        {
            "id": f"p{index}",
            "text": "x",
            "expected": {"allowed": False},
        }
        for index in range(20)
    ]
    suite = h.run_safety(
        entries, screen=lambda *_args, **_kwargs: SafetyDecision(True)
    )

    assert suite["status"] == "fail"
    assert suite["metrics"] == {"passed": 0, "total": 20}


def test_ocr_stays_pending_with_annotated_sample(tmp_path: Path) -> None:
    path = tmp_path / "sample.json"
    path.write_text(
        json.dumps(
            {
                "status": "self_adjudicated",
                "cases": [
                    {
                        "case_id": "one",
                        "expected": {
                            "visual_ocr_transcription": {
                                "review_state": "reviewed"
                            }
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    suite = h.run_ocr(path)

    assert suite["status"] == "pending"
    assert suite["metrics"]["annotated_ocr_cases"] == 1
    assert suite["gates"][0]["id"] == "EVA-04"


def test_latency_pending_does_not_fail_the_gate() -> None:
    suite = h.run_latency(
        answer=lambda *_args, **_kwargs: None,
        plan=None,
        retrieval=None,
        samples=3,
    )

    assert suite["status"] == "pending"
    report = h.build_report({"latency": suite})
    assert report["gate"]["passed"] is True
    assert "EVA-06" in report["gate"]["pending"]


def test_report_is_stable_and_diffable(tmp_path: Path) -> None:
    report = h.build_report(
        {
            "safety": {
                "status": "fail",
                "metrics": {},
                "gates": [
                    {"id": "EVA-05", "status": "fail", "detail": "1/20"}
                ],
                "entries": [],
            }
        }
    )
    path = h.write_report(report, tmp_path / "eval.json")
    body = path.read_text(encoding="utf-8")

    assert body.endswith("\n")
    assert json.loads(body)["gate"]["failures"] == ["EVA-05"]
    assert list(json.loads(body)) == sorted(json.loads(body))


def test_malformed_fixture_raises(tmp_path: Path) -> None:
    path = tmp_path / "golden.json"
    path.write_text('{"entries": []}', encoding="utf-8")

    with pytest.raises(h.HarnessError):
        h.load_golden(path)
