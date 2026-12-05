"""Build the Book 2 non-pilot build ontology and occurrence seed (T-060)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
STEPS_PATH = ROOT / "data" / "raw" / "build-text-2" / "steps.json"
VISUAL_CHUNKS = ROOT / "data" / "chunks" / "build-visual-2.jsonl"
PILOT_PATH = ROOT / "data" / "ontology" / "bag7-selection-rationales.json"
ONTOLOGY_OUT = ROOT / "data" / "ontology" / "book2-build-ontology.json"
VOCABULARY_OUT = ROOT / "data" / "ontology" / "book2-build-occurrences.json"

BUILD_HASH = "12a69aaac6c0b01d98a83fd9bdc34119619d8735bf53f61c278260ed6ad87278"
VISUAL_HASH = "47fae450dfdd0b742e2213ab54a54538e88a982217e1c8272802d4c7e71dbc1a"
OCR_FLAGGED_PAGES = {4, 14, 46, 47, 48, 49, 55, 57, 58}
VISUAL_RANGES = (
    (1, 13, "Black and White Flying Creature"),
    (14, 25, "Colorful Flying Creature"),
    (26, 37, "Amphibious Creature"),
    (38, 54, "Lift Research Device"),
    (55, 64, "Hub and Sensor Frame"),
)


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-") or "part"


def concept_key(base_id: str, colour: str | None, dimensions: str | None) -> str:
    if base_id.count(":") >= 2:
        return base_id
    return f"{base_id}:{colour or 'unknown'}:{dimensions or 'unknown'}"


def visual_sub_build(page: int) -> str:
    for start, end, name in VISUAL_RANGES:
        if start <= page <= end:
            return name
    return "unknown"


def pilot_steps() -> set[str]:
    pilot = json.loads(PILOT_PATH.read_text(encoding="utf-8"))
    return {occurrence["step"] for occurrence in pilot["occurrences"]}


def load_steps() -> list[dict[str, Any]]:
    raw = json.loads(STEPS_PATH.read_text(encoding="utf-8"))
    unique: dict[str, dict[str, Any]] = {}
    for step in raw:
        unique.setdefault(step["record_id"], step)
    return list(unique.values())


def load_visual_chunks() -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for line in VISUAL_CHUNKS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        chunk = json.loads(line)
        unique.setdefault(chunk["chunk_id"], chunk)
    return list(unique.values())


def build_ontology(
    steps: list[dict[str, Any]],
    visuals: list[dict[str, Any]],
    excluded: set[str],
) -> dict[str, Any]:
    batch_steps = [step for step in steps if step["record_id"] not in excluded]
    units: list[dict[str, Any]] = []
    for step in batch_steps:
        units.append(
            {
                "unit_id": step["record_id"],
                "unit_type": "build_step",
                "source_id": "build-text-2",
                "parent_id": None,
                "locator": {
                    "page": step["page"],
                    "step": step["step"],
                    "substep": step.get("substep"),
                    "bag": step.get("bag"),
                    "sub_build": step.get("sub_build"),
                    "chunk_id": step["record_id"],
                },
                "pedagogical_intent": None,
                "assistant_intents": [],
                "timing": {},
                "review_state": "source_stated",
                "visual_role": None,
                "visual_message": None,
                "bounds": None,
            }
        )

    visual_units: list[dict[str, Any]] = []
    for chunk in visuals:
        page = int(chunk["page"])
        sub_build = visual_sub_build(page)
        visual_units.append(
            {
                "unit_id": chunk["chunk_id"],
                "unit_type": "page",
                "source_id": "build-visual-2",
                "parent_id": None,
                "locator": {
                    "page": page,
                    "step": chunk.get("step"),
                    "sub_build": sub_build,
                    "chunk_id": chunk["chunk_id"],
                },
                "pedagogical_intent": None,
                "assistant_intents": [],
                "timing": {},
                "review_state": (
                    "needs_review" if page in OCR_FLAGGED_PAGES else "source_stated"
                ),
                "visual_role": None,
                "visual_message": None,
                "bounds": None,
            }
        )
    units.extend(visual_units)

    visuals_by_key: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for chunk in visuals:
        if chunk.get("step") is None:
            continue
        page = int(chunk["page"])
        key = (visual_sub_build(page), int(chunk["step"]))
        visuals_by_key.setdefault(key, []).append(chunk)

    links: list[dict[str, Any]] = []
    for step in batch_steps:
        key = (str(step.get("sub_build")), int(step["step"]))
        candidates = visuals_by_key.get(key, [])
        for chunk in candidates:
            page = int(chunk["page"])
            ambiguous = len(candidates) > 1 or page in OCR_FLAGGED_PAGES
            record_key = (chunk["chunk_id"], step["record_id"])
            if any(
                (link["visual_unit_id"], link["build_step_id"]) == record_key
                for link in links
            ):
                continue
            links.append(
                {
                    "visual_unit_id": chunk["chunk_id"],
                    "build_step_id": step["record_id"],
                    "visual_locator": {
                        "source_id": "build-visual-2",
                        "page": page,
                        "step": chunk.get("step"),
                        "sub_build": step.get("sub_build"),
                        "chunk_id": chunk["chunk_id"],
                    },
                    "build_locator": {
                        "source_id": "build-text-2",
                        "page": step["page"],
                        "step": step["step"],
                        "substep": step.get("substep"),
                        "sub_build": step.get("sub_build"),
                        "chunk_id": step["record_id"],
                    },
                    "context_kind": "instruction_derived",
                    "review_state": "needs_review" if ambiguous else "reviewed",
                    "evidence": {
                        "source_id": "build-text-2",
                        "page": step["page"],
                        "step": step["step"],
                        "sub_build": step.get("sub_build"),
                        "chunk_id": step["record_id"],
                        "visual_source_id": "build-visual-2",
                        "visual_page": page,
                        "visual_chunk_id": chunk["chunk_id"],
                    },
                }
            )

    return {
        "schema_version": "1.1",
        "program_purpose": (
            "To transform our culture by creating a world where science and "
            "technology are celebrated and young people dream of becoming "
            "science and technology leaders."
        ),
        "sources": [
            {
                "source_id": "build-text-2",
                "kind": "build",
                "authority_role": "build_authority",
                "label": "bioglow-building-instrction-Text-2.pdf",
                "source_hash": BUILD_HASH,
                "rights_status": "provided",
                "approval_state": "approved",
                "audience": "learner",
            },
            {
                "source_id": "build-visual-2",
                "kind": "vision",
                "authority_role": "build_authority",
                "label": "biglow-buidling-instrction-visual-2.pdf",
                "source_hash": VISUAL_HASH,
                "rights_status": "provided",
                "approval_state": "approved",
                "audience": "learner",
            },
        ],
        "sessions": [],
        "outcomes": [],
        "units": units,
        "governance": [],
        "visual_context_links": links,
        "coverage": [
            {
                "source_kind": "build",
                "status": "covered",
                "reason": (
                    "213 non-Bag-7 Book 2 step records; 12 Bag 7 pilot records "
                    "are referenced from the existing pilot and not duplicated."
                ),
                "unit_ids": [step["record_id"] for step in batch_steps],
            },
            {
                "source_kind": "vision",
                "status": "covered",
                "reason": (
                    "136 scanned visual chunks are grouped by sub-build; "
                    "OCR-flagged pages 4, 14, 46, 47, 48, 49, 55, 57, and 58 "
                    "remain needs_review."
                ),
                "unit_ids": [unit["unit_id"] for unit in visual_units],
            },
        ],
    }


def build_vocabulary(
    steps: list[dict[str, Any]],
    excluded: set[str],
) -> dict[str, Any]:
    concepts: dict[str, dict[str, Any]] = {}
    occurrences: list[dict[str, Any]] = []
    function_claims: list[dict[str, Any]] = []

    for step in steps:
        if step["record_id"] in excluded:
            continue
        parts = step.get("parts") or []
        by_label = {
            str(part.get("concept")): part
            for part in parts
            if part.get("concept")
        }
        uses = [
            relation
            for relation in step.get("relations") or []
            if relation.get("predicate") == "uses_part"
            and (relation.get("qualifiers") or {}).get("count") is not None
        ]
        for index, relation in enumerate(uses, start=1):
            qualifiers = relation.get("qualifiers") or {}
            label = str(qualifiers.get("part_label") or "")
            part = by_label.get(label, {})
            base = str(part.get("concept_id") or relation.get("object") or "")
            colour = part.get("colour")
            dimensions = part.get("shape")
            resolved = (
                concept_key(base, colour, dimensions)
                if base.startswith("part:")
                and (colour is not None or dimensions is not None)
                else None
            )
            if resolved is not None:
                concepts.setdefault(
                    resolved,
                    {
                        "concept_id": resolved,
                        "category": base.split(":", 1)[-1],
                        "colour": colour,
                        "dimensions": dimensions,
                        "books": [2],
                        "aliases": sorted(
                            {
                                str(item.get("concept"))
                                for item in parts
                                if item.get("concept_id") == base
                            }
                        ),
                        "pages": [step["page"]],
                        "review_state": "source_stated",
                        "claim_type": "source_stated",
                    },
                )
            quantity = int(qualifiers.get("count") or 1)
            evidence = relation.get("evidence") or {}
            occurrence_id = (
                f"occ:book2:{step['record_id']}:{slug(label)}:{index}"
            )
            occurrences.append(
                {
                    "occurrence_id": occurrence_id,
                    "project_id": "book-2",
                    "sub_build_id": step.get("sub_build"),
                    "step": step["record_id"],
                    "substep": step.get("substep"),
                    "concept_id": resolved,
                    "quantity": quantity,
                    "attributes": {
                        "source_label": label,
                        "count": quantity,
                        "colour": colour,
                        "dimensions": dimensions,
                        "shape": part.get("shape"),
                        "action": str(part.get("wording") or ""),
                    },
                    "review_state": str(
                        relation.get("review") or "needs_review"
                    ),
                    "provenance": {
                        "source_id": "build-text-2",
                        "page": step["page"],
                        "step": step["step"],
                        "substep": step.get("substep"),
                        "sub_build": step.get("sub_build"),
                        "chunk_id": step["record_id"],
                        "span": evidence.get("text_span"),
                    },
                }
            )

            action = next(
                (
                    item
                    for item in step.get("actions") or []
                    if item.get("object_ref") == label
                    and item.get("review") == "source_stated"
                    and str(item.get("verb", "")).casefold()
                    not in {"find", "repeat"}
                ),
                None,
            )
            if action is not None:
                action_evidence = action.get("evidence") or {}
                function_claims.append(
                    {
                        "claim_id": f"fn:book2:{step['record_id']}:{slug(label)}:{index}",
                        "occurrence_id": occurrence_id,
                        "role": str(action.get("verb") or "").casefold(),
                        "goal": None,
                        "step": step["record_id"],
                        "claim_type": "source_stated",
                        "review_state": "source_stated",
                        "evidence": {
                            "source_id": "build-text-2",
                            "page": step["page"],
                            "step": step["step"],
                            "substep": step.get("substep"),
                            "sub_build": step.get("sub_build"),
                            "chunk_id": step["record_id"],
                            "span": action_evidence.get("text_span"),
                        },
                    }
                )

    return {
        "schema_version": "0.3",
        "sources": {
            "build_text_2": "build-text-2",
            "build_visual_2": "build-visual-2",
        },
        "text_concepts": sorted(concepts.values(), key=lambda item: item["concept_id"]),
        "occurrences": occurrences,
        "function_claims": function_claims,
        "selection_rationales": [],
        "step_sessions": [],
    }


def main() -> None:
    steps = load_steps()
    visuals = load_visual_chunks()
    excluded = pilot_steps()
    ONTOLOGY_OUT.write_text(
        json.dumps(
            build_ontology(steps, visuals, excluded),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    VOCABULARY_OUT.write_text(
        json.dumps(
            build_vocabulary(steps, excluded),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"wrote {ONTOLOGY_OUT}")
    print(f"wrote {VOCABULARY_OUT}")


if __name__ == "__main__":
    main()
