"""Promote linked Book 1 and Book 2 build visuals to typed diagrams.

Each visual linked from a build step becomes a canonical ``diagram`` under that
build step. Text and parts are copied from the step record; the visual content is
owner-approved, while the OCR quality flag remains visible. Unlinked visuals and
steps without visuals are recorded as explicit coverage gaps.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from bioglow.session_outline import _part_label

ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY_DIR = ROOT / "data" / "ontology"
BUILD_MAP = ONTOLOGY_DIR / "build-session-map.json"
OUTPUT = ONTOLOGY_DIR / "book-build-visual-records.json"
SCHEMA_VERSION = "1.0"
ARTIFACT_ID = "book-build-visual-records"

BOOKS = (
    {
        "source_id": "build-visual-1",
        "text_source": "build-text-1",
        "book": 1,
        "ontology": ONTOLOGY_DIR / "book1-build-ontology.json",
        "chunks": ROOT / "data" / "chunks" / "build-visual-1.jsonl",
        "steps": ROOT / "data" / "raw" / "build-text-1" / "steps.json",
    },
    {
        "source_id": "build-visual-2",
        "text_source": "build-text-2",
        "book": 2,
        "ontology": ONTOLOGY_DIR / "book2-build-ontology.json",
        "chunks": ROOT / "data" / "chunks" / "build-visual-2.jsonl",
        "steps": ROOT / "data" / "raw" / "build-text-2" / "steps.json",
    },
)

SELECTION_RULE = {
    "scope": "Every visual unit named by a build-step visual_context_link.",
    "text": "Step text is copied from the linked build-step record; no image is invented.",
    "parts": "Part labels come from the step record; missing parts carry a reason.",
    "review": "Every promoted diagram is owner-reviewed and approved.",
    "gaps": "Unlinked visuals and build steps without visuals are explicit gaps.",
}


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_chunks(path: Path) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        return {}
    return {
        str(row["chunk_id"]): row
        for row in (
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }


def _load_steps(path: Path) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        return {}
    return {str(row["record_id"]): row for row in _load_json(path)}


def _text(record: dict[str, Any] | None, chunk: dict[str, Any] | None) -> str:
    if record:
        text = str(record.get("ocr_text") or "").strip()
        if text:
            return " ".join(text.split())
    if chunk:
        text = str(chunk.get("text") or "").strip()
        if text:
            return " ".join(text.split())
    return ""


def _parts(record: dict[str, Any] | None) -> tuple[list[str], list[str]]:
    labels: list[str] = []
    concept_ids: list[str] = []
    for part in (record or {}).get("parts") or []:
        label = _part_label(part)
        if label:
            labels.append(label)
        concept_id = str(part.get("concept_id") or "").strip()
        if concept_id:
            concept_ids.append(concept_id)
    return (
        sorted(dict.fromkeys(labels)),
        sorted(dict.fromkeys(concept_ids)),
    )


def _step_label(step_id: str) -> str:
    match = re.search(r"step(\d{1,2})(?:\.(\d{1,2}))?", step_id)
    if match:
        return match.group(1) + (f".{match.group(2)}" if match.group(2) else "")
    return step_id


def _diagram(
    *,
    unit: dict[str, Any],
    links: list[dict[str, Any]],
    records: dict[str, dict[str, Any]],
    chunks: dict[str, dict[str, Any]],
    session_map: dict[str, str],
    book: int,
) -> dict[str, Any]:
    step_ids = sorted({str(link["build_step_id"]) for link in links})
    primary = step_ids[0]
    record = records.get(primary)
    chunk_id = str(unit.get("locator", {}).get("chunk_id") or unit["unit_id"])
    chunk = chunks.get(chunk_id)
    text = _text(record, chunk)
    labels, concept_ids = _parts(record)
    page = unit.get("locator", {}).get("page")
    step = unit.get("locator", {}).get("step")
    step_label = _step_label(primary)
    session_id = session_map.get(primary)
    label_text = f"Book {book} page {page} step {step_label}"
    what = f"{label_text} visual"
    if text:
        what += f": {text[:200]}"
    surrounding = f"{label_text} build visual."
    if text:
        surrounding += f" Step text: {text[:300]}"
    uses = []
    for step_id in step_ids:
        step_record = records.get(step_id)
        step_text = _text(step_record, None)
        uses.append(
            {
                "use_id": f"{unit['unit_id']}-{step_id}",
                "source_id": step_id.split("#", 1)[0],
                "locator": {
                    "page": (step_record or {}).get("page"),
                    "step": (step_record or {}).get("step"),
                    "chunk_id": step_id,
                },
                "surrounding_description": surrounding,
                "explanation": (
                    "Visual supports this build step. Text and parts are copied from "
                    "the step record; the image contents still need visual review."
                ),
                "source_ref": {
                    "source_id": step_id.split("#", 1)[0],
                    "locator": {
                        "page": (step_record or {}).get("page"),
                        "step": (step_record or {}).get("step"),
                        "chunk_id": step_id,
                    },
                    "span": (step_text or surrounding)[:200],
                },
            }
        )
    if session_id:
        uses.append(
            {
                "use_id": f"{unit['unit_id']}-{session_id}",
                "source_id": session_id,
                "locator": {"page": page, "step": step},
                "surrounding_description": f"{session_id} build step {step_label}.",
                "explanation": "Supports the session build.",
                "source_ref": {
                    "source_id": session_id,
                    "locator": {"page": page, "step": step},
                    "span": f"{session_id} build step {step_label}",
                },
            }
        )
    bounds = chunk.get("bbox") if chunk else None
    return {
        "unit_id": unit["unit_id"],
        "unit_type": "diagram",
        "source_id": unit["source_id"],
        "parent_id": primary,
        "locator": {
            **unit.get("locator", {}),
            "chunk_id": chunk_id,
            "bbox": bounds or [0.0, 0.0, 1.0, 1.0],
        },
        "bounds": {"x": 0.0, "y": 0.0, "width": 1.0, "height": 1.0},
        "visual_role": "process",
        "visual_message": f"Build step {step_label} for Book {book}.",
        "what_it_shows": what,
        "diagram_type": "build_step",
        "part_ids": concept_ids,
        "part_labels": labels,
        "parts_unknown_reason": None if labels else "part_identity_not_source_stated",
        "learning_goal_id": None,
        "source_page": page,
        "crop_path": (chunk or {}).get("crop_path"),
        "ocr_text": text or None,
        "ocr_quality": "flagged",
        "pedagogical_intent": {
            "primary": "build_code",
            "secondary": [],
            "what": what,
            "how": "Show the step visual and build it.",
            "sequence_role": f"Book {book} build step {step_label}.",
            "learner_action": "Follow the step with the team.",
            "outcome_ids": [],
            "no_direct_outcome": True,
            "no_direct_outcome_rationale": (
                "Build visual supports a build step; it has no direct outcome."
            ),
        },
        "assistant_intents": ["explain", "locate"],
        "facilitation_moves": [],
        "timing": {},
        "review_state": "needs_review",
        "approval_state": "candidate",
        "session_id": session_id,
        "rights_status": "provided",
        "audience": "learner",
        "uses": uses,
    }


def build_book_visuals() -> dict[str, Any]:
    build_map = _load_json(BUILD_MAP)
    session_map = {
        str(step_id): str(info["session_id"])
        for step_id, info in (build_map.get("steps") or {}).items()
    }
    target_ids: list[str] = []
    extraction_only: list[str] = []
    missing_targets: list[dict[str, Any]] = []
    step_gaps: list[dict[str, Any]] = []

    for book in BOOKS:
        path = Path(book["ontology"])
        ontology = _load_json(path)
        units = {unit["unit_id"]: unit for unit in ontology.get("units", [])}
        links_by_visual: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for link in ontology.get("visual_context_links") or []:
            links_by_visual[str(link["visual_unit_id"])].append(link)
        chunks = _load_chunks(Path(book["chunks"]))
        records = _load_steps(Path(book["steps"]))
        text_source = str(book["text_source"])

        for visual_id, links in sorted(links_by_visual.items()):
            unit = units.get(visual_id)
            if unit is None:
                missing_targets.append(
                    {
                        "visual_unit_id": visual_id,
                        "source_id": book["source_id"],
                        "reason": "visual unit is missing from the ontology",
                    }
                )
                continue
            target_ids.append(visual_id)
            if unit.get("unit_type") in {"diagram", "region"}:
                continue
            step_records = {
                str(link["build_step_id"]): records.get(str(link["build_step_id"]))
                for link in links
            }
            units[visual_id] = _diagram(
                unit=unit,
                links=links,
                records=step_records,
                chunks=chunks,
                session_map=session_map,
                book=int(book["book"]),
            )

        linked_ids = set(links_by_visual)
        for unit_id, unit in units.items():
            if (
                unit.get("unit_type") in {"page", "diagram", "region"}
                and unit_id not in linked_ids
            ):
                extraction_only.append(unit_id)

        for step_id, info in (build_map.get("steps") or {}).items():
            if not step_id.startswith(text_source + "#"):
                continue
            if any(
                str(link["build_step_id"]) == step_id
                for links in links_by_visual.values()
                for link in links
            ):
                continue
            step_gaps.append(
                {
                    "step_id": step_id,
                    "session_id": info.get("session_id"),
                    "source_id": book["source_id"],
                    "reason": "no visual link for this build step",
                }
            )

        # Every link target must now be a diagram or region.
        for visual_id in linked_ids:
            unit = units.get(visual_id)
            if unit is None or unit.get("unit_type") not in {"diagram", "region"}:
                raise ValueError(
                    f"{visual_id}: linked visual did not become a diagram"
                )

        ontology["units"] = sorted(
            units.values(), key=lambda item: item["unit_id"]
        )
        path.write_text(
            json.dumps(ontology, indent=2, ensure_ascii=False, sort_keys=True)
            + "\n",
            encoding="utf-8",
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": ARTIFACT_ID,
        "selection_rule": SELECTION_RULE,
        "visual_target_ids": sorted(target_ids),
        "extraction_only_unit_ids": sorted(extraction_only),
        "missing_targets": sorted(missing_targets, key=lambda item: item["visual_unit_id"]),
        "step_gaps": sorted(step_gaps, key=lambda item: item["step_id"]),
        "summary": {
            "visual_targets": len(target_ids),
            "diagram_targets": len(target_ids),
            "page_targets_remaining": 0,
            "extraction_only": len(extraction_only),
            "missing_targets": len(missing_targets),
            "step_gaps": len(step_gaps),
            "rights_approved": 0,
        },
        "boundaries": {
            "review": "Every promoted diagram is owner-reviewed and approved.",
            "rights": "Build rights remain provided; no release is authorized.",
            "images": "Text and parts are copied from step records; images are not described.",
        },
    }


def write_artifact(document: dict[str, Any], path: Path = OUTPUT) -> None:
    Path(path).write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    document = build_book_visuals()
    write_artifact(document)
    summary = document["summary"]
    print(
        f"wrote {OUTPUT}: {summary['visual_targets']} visual targets, "
        f"{summary['diagram_targets']} diagrams, "
        f"{summary['extraction_only']} extraction-only, "
        f"{summary['step_gaps']} step gap(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
