"""Generate the core and XLR golden sets from the canonical ontology."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.answer_builder import load_answer_bundle  # noqa: E402
from bioglow.session_outline import (  # noqa: E402
    _activity_relations,
    _part_label,
    _required_and_related,
)

OUT_DIR = REPO_ROOT / "data" / "evaluation"
CORE_PATH = OUT_DIR / "core-golden-set.json"
XLR_PATH = OUT_DIR / "xlr-golden-set.json"
XLR_UNITS = (
    "XLR-001-U001",
    "XLR-002-U008",
    "XLR-002-U017",
    "XLR-003-U001",
    "XLR-004-U002",
    "XLR-005-U002",
    "XLR-006-U003",
    "XLR-006-U009",
)


def _entry(
    entry_id: str,
    *,
    session: str,
    question: str,
    expect_all: list[str],
    expect_any: list[str] | None = None,
    expect_text: str | None = None,
    audience: str = "coach",
    status: str = "answered",
    cross_session: bool = False,
    include_supplements: bool = False,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": entry_id,
        "session": session,
        "question": question,
        "audience": audience,
        "expect_status": status,
        "expect_all": sorted(dict.fromkeys(expect_all)),
        "expect_any": sorted(dict.fromkeys(expect_any or [])),
        "include_supplements": include_supplements,
        "expect_cross_session": cross_session,
    }
    if expect_text:
        entry["expect_text"] = expect_text
    return entry


def build_core_entries(bundle: Any) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    relations = _activity_relations(bundle.outline)
    for number in range(1, 11):
        session_id = f"session-{number}"
        session = bundle.outline.sessions[session_id]
        entries.append(
            _entry(
                f"core-{number}-outcomes",
                session=session_id,
                question=f"What are the Session {number} outcomes?",
                expect_all=list(session.outcome_ids),
                expect_any=[session_id],
            )
        )
        activities = sorted(
            (
                unit
                for unit in bundle.outline.units_by_session.get(session_id, ())
                if unit.unit_type == "activity"
            ),
            key=lambda unit: (unit.sequence or 999, unit.unit_id),
        )
        core = [unit for unit in activities if unit.activity_role != "challenge"]
        challenges = [unit for unit in activities if unit.activity_role == "challenge"]
        for index, unit in enumerate(core, start=1):
            entries.append(
                _entry(
                    f"core-{number}-activity-{index}-tasks",
                    session=session_id,
                    question=f"What does Session {number} Activity {index} ask?",
                    expect_all=[unit.unit_id]
                    + [str(task.get("task_id")) for task in unit.tasks],
                )
            )
        if challenges:
            challenge = challenges[0]
            entries.append(
                _entry(
                    f"core-{number}-challenge-tasks",
                    session=session_id,
                    question=f"What does Session {number} Challenge 1 ask?",
                    expect_all=[challenge.unit_id]
                    + [str(task.get("task_id")) for task in challenge.tasks],
                )
            )
        # Build question: only when every required step resolves to the map.
        map_ids = set(bundle.outline.build_map.get("steps") or {}) | set(
            bundle.outline.build_map.get("planned_steps") or {}
        )
        for index, unit in enumerate(core, start=1):
            required, _related = _required_and_related(unit, relations.get(unit.unit_id))
            if required:
                if all(step_id in map_ids for step_id in required):
                    entries.append(
                        _entry(
                            f"core-{number}-activity-{index}-build",
                            session=session_id,
                            question=f"What does Session {number} Activity {index} build?",
                            expect_all=required,
                        )
                    )
                break
        else:
            first = core[0] if core else None
            if first is not None:
                entries.append(
                    _entry(
                        f"core-{number}-activity-1-build",
                        session=session_id,
                        question=f"What does Session {number} Activity 1 build?",
                        expect_all=[first.unit_id],
                        expect_text="No required build",
                    )
                )
        # Session 6 exact visual, part, and related edges.
        if session_id == "session-6":
            entries.append(
                _entry(
                    "core-6-visual-sensor",
                    session=session_id,
                    question="Which image shows the sensor attached in Session 6?",
                    expect_all=[
                        "build-text-2#p017-step07.1-hub-and-sensor-frame",
                        "build-text-2#p017-step07.2-hub-and-sensor-frame",
                        "build-visual-2#p059-step07",
                    ],
                )
            )
            entries.append(
                _entry(
                    "core-6-parts-step-5-2",
                    session=session_id,
                    question="Which parts does step 5.2 use in Session 6?",
                    expect_all=[
                        "build-text-2#p017-step05.2-hub-and-sensor-frame"
                    ],
                    expect_any=[
                        "build-text-2#p017-step05.2-hub-and-sensor-frame#part01"
                    ],
                    expect_text="light gray 1x6 brick",
                )
            )
            entries.append(
                _entry(
                    "core-6-related-base-model",
                    session=session_id,
                    question="What base model does the frame attach to in Session 6?",
                    expect_all=["activity-6-2"],
                    expect_any=[
                        "build-text-2#p013-step01.2-lift-research-device",
                        "build-text-2#p016-step29-lift-research-device",
                    ],
                    expect_text="Related build — not required",
                )
            )
        # Session 5 part question, because its required build links are stale.
        if session_id == "session-5":
            step_id = next(
                (
                    step_id
                    for step_id, record, _info in _iter_steps(bundle, session_id)
                    if record.get("step") == 11 and str(record.get("substep")) == "2"
                ),
                None,
            )
            if step_id is not None:
                record = bundle.raw_steps[step_id]
                labels = [
                    label
                    for part in record.get("parts") or []
                    if (label := _part_label(part)) is not None
                ]
                entries.append(
                    _entry(
                        "core-5-parts-step-11-2",
                        session=session_id,
                        question="Which parts does step 11.2 use in Session 5?",
                        expect_all=[step_id],
                        expect_text=labels[0] if labels else "Step 11.2 uses",
                    )
                )
        # One more no-build question for sessions whose only build question exists.
        if session_id in {
            "session-1",
            "session-2",
            "session-3",
            "session-4",
            "session-5",
            "session-8",
            "session-9",
            "session-10",
        }:
            no_build = next(
                (
                    (index, unit)
                    for index, unit in enumerate(core, start=1)
                    if not _required_and_related(
                        unit, relations.get(unit.unit_id)
                    )[0]
                ),
                None,
            )
            if no_build is not None:
                index, unit = no_build
                entries.append(
                    _entry(
                        f"core-{number}-activity-{index}-no-build",
                        session=session_id,
                        question=(
                            f"What does Session {number} Activity {index} build?"
                        ),
                        expect_all=[unit.unit_id],
                        expect_text="No required build",
                    )
                )
        # Negative: a build from another session must refuse.
        negative_objects = {
            1: (
                "research device",
                ["activity-6-2", "build-text-2#p016-step01.1-hub-and-sensor-frame"],
            ),
            2: (
                "tree",
                ["activity-1-2", "build-text-1#p002-step01.1"],
            ),
            3: (
                "treehouse camp",
                ["activity-4-1", "build-s4-treehouse-camp#p001-step01"],
            ),
            4: (
                "lift platform",
                ["activity-5-1", "build-text-2#p013-step01.2-lift-research-device"],
            ),
            5: (
                "animal alarm",
                ["activity-3-1", "build-s3-animal-alarm#p001-step01"],
            ),
            6: (
                "tree",
                ["activity-1-2", "build-text-1#p002-step01.1"],
            ),
            7: (
                "lift platform",
                ["activity-5-1", "build-text-2#p013-step01.2-lift-research-device"],
            ),
            8: (
                "tree",
                ["activity-1-2", "build-text-1#p002-step01.1"],
            ),
            9: (
                "animal alarm",
                ["activity-3-1", "build-s3-animal-alarm#p001-step01"],
            ),
            10: (
                "animal alarm",
                ["activity-3-1", "build-s3-animal-alarm#p001-step01"],
            ),
        }
        negative_object, nearest = negative_objects[number]
        question = (
            f"What are the steps to build the {negative_object} in Session {number}?"
        )
        entries.append(
            _entry(
                f"core-{number}-negative",
                session=session_id,
                question=question,
                expect_all=[],
                expect_any=nearest,
                status="refused",
                cross_session=True,
            )
        )
    return entries


def _iter_steps(bundle: Any, session_id: str) -> Any:
    for key in ("steps", "planned_steps"):
        for step_id, info in (bundle.outline.build_map.get(key) or {}).items():
            if info.get("session_id") == session_id:
                yield step_id, bundle.raw_steps.get(step_id, {}), info


def build_xlr_entries() -> list[dict[str, Any]]:
    units = json.loads(
        (REPO_ROOT / "data/ontology/complementary-semantic-units.json").read_text(
            encoding="utf-8"
        )
    )["units"]
    by_id = {str(unit["unit_id"]): unit for unit in units}
    entries: list[dict[str, Any]] = []
    for unit_id in XLR_UNITS:
        unit = by_id[unit_id]
        title = str(unit["title"]).rstrip("? ").strip()
        entries.append(
            _entry(
                f"xlr-{unit_id.lower()}",
                session="",
                question=f"What is {title}?",
                expect_all=[unit_id, f"{unit_id}#c01"],
                include_supplements=True,
            )
        )
    entries.append(
        _entry(
            "xlr-negative",
            session="",
            question="What is the photosynthesis worksheet?",
            expect_all=[],
            status="refused",
        )
    )
    return entries


def main() -> int:
    bundle = load_answer_bundle()
    core = {
        "schema_version": "1.0",
        "suite": "core",
        "entries": build_core_entries(bundle),
    }
    xlr = {
        "schema_version": "1.0",
        "suite": "xlr",
        "entries": build_xlr_entries(),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CORE_PATH.write_text(
        json.dumps(core, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    XLR_PATH.write_text(
        json.dumps(xlr, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {CORE_PATH} ({len(core['entries'])} entries)")
    print(f"wrote {XLR_PATH} ({len(xlr['entries'])} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
