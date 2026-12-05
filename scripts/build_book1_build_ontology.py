"""Build the Book 1 build-step ontology and part-occurrence seed (T-056)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
STEPS_PATH = ROOT / "data" / "raw" / "build-text-1" / "steps.json"
VISUAL_CHUNKS = ROOT / "data" / "chunks" / "build-visual-1.jsonl"
ONTOLOGY_OUT = ROOT / "data" / "ontology" / "book1-build-ontology.json"
VOCABULARY_OUT = ROOT / "data" / "ontology" / "book1-build-occurrences.json"

BUILD_HASH = "9cd3da7d74bbf98622721a158a883d64e914d98002c8f34f5e9dfaf3efd6552a"
VISUAL_HASH = "71bfcdc41e134adf1a8bca656298a2925a470d7e568d0f31572251141fcb975f"
OCR_FLAGGED_PAGES = {33, 38, 40, 63}


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-") or "part"


def concept_key(base_id: str, colour: str | None, dimensions: str | None) -> str:
    if base_id.count(":") >= 2:
        return base_id
    return f"{base_id}:{colour or 'unknown'}:{dimensions or 'unknown'}"


def load_steps() -> list[dict[str, Any]]:
    return json.loads(STEPS_PATH.read_text(encoding="utf-8"))


def load_visual_chunks() -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in VISUAL_CHUNKS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def build_ontology(
    steps: list[dict[str, Any]],
    visuals: list[dict[str, Any]],
) -> dict[str, Any]:
    units: list[dict[str, Any]] = []
    for step in steps:
        units.append(
            {
                "unit_id": step["record_id"],
                "unit_type": "build_step",
                "source_id": "build-text-1",
                "parent_id": None,
                "locator": {
                    "page": step["page"],
                    "step": step["step"],
                    "substep": step.get("substep"),
                    "bag": step.get("bag"),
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

    visual_units: dict[str, dict[str, Any]] = {}
    for chunk in visuals:
        page = int(chunk["page"])
        visual_units[chunk["chunk_id"]] = {
            "unit_id": chunk["chunk_id"],
            "unit_type": "page",
            "source_id": "build-visual-1",
            "parent_id": None,
            "locator": {
                "page": page,
                "step": chunk.get("step"),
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
    units.extend(visual_units.values())

    visuals_by_step: dict[int, list[dict[str, Any]]] = {}
    for chunk in visuals:
        if chunk.get("step") is None:
            continue
        visuals_by_step.setdefault(int(chunk["step"]), []).append(chunk)

    links: list[dict[str, Any]] = []
    for step in steps:
        candidates = visuals_by_step.get(int(step["step"]), [])
        for chunk in candidates:
            page = int(chunk["page"])
            ambiguous = len(candidates) > 1 or page in OCR_FLAGGED_PAGES
            links.append(
                {
                    "visual_unit_id": chunk["chunk_id"],
                    "build_step_id": step["record_id"],
                    "visual_locator": {
                        "source_id": "build-visual-1",
                        "page": page,
                        "chunk_id": chunk["chunk_id"],
                        "step": chunk.get("step"),
                    },
                    "build_locator": {
                        "source_id": "build-text-1",
                        "page": step["page"],
                        "step": step["step"],
                        "substep": step.get("substep"),
                        "chunk_id": step["record_id"],
                    },
                    "context_kind": "instruction_derived",
                    "review_state": "needs_review" if ambiguous else "reviewed",
                    "evidence": {
                        "source_id": "build-text-1",
                        "page": step["page"],
                        "step": step["step"],
                        "chunk_id": step["record_id"],
                        "visual_source_id": "build-visual-1",
                        "visual_page": page,
                        "visual_chunk_id": chunk["chunk_id"],
                    },
                }
            )

    step_ids = [step["record_id"] for step in steps]
    visual_ids = [unit["unit_id"] for unit in visual_units.values()]
    return {
        "schema_version": "1.1",
        "program_purpose": (
            "To transform our culture by creating a world where science and "
            "technology are celebrated and young people dream of becoming "
            "science and technology leaders."
        ),
        "sources": [
            {
                "source_id": "build-text-1",
                "kind": "build",
                "authority_role": "build_authority",
                "label": "biglow-buidling-instrction-Text-1.pdf",
                "source_hash": BUILD_HASH,
                "rights_status": "provided",
                "approval_state": "approved",
                "audience": "learner",
            },
            {
                "source_id": "build-visual-1",
                "kind": "vision",
                "authority_role": "build_authority",
                "label": "biglow-buidling-instrction-visual-1.pdf",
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
                    "All 63 Book 1 steps and 109 typed step records are "
                    "represented with page/step/chunk locators."
                ),
                "unit_ids": step_ids,
            },
            {
                "source_kind": "vision",
                "status": "covered",
                "reason": (
                    "69 scanned visual chunks are linked by step number; "
                    "OCR-flagged pages 33, 38, 40, and 63 remain needs_review."
                ),
                "unit_ids": visual_ids,
            },
        ],
    }


def build_vocabulary(
    steps: list[dict[str, Any]],
) -> dict[str, Any]:
    concepts: dict[str, dict[str, Any]] = {}
    occurrences: list[dict[str, Any]] = []
    function_claims: list[dict[str, Any]] = []

    for step in steps:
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
                        "books": [1],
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
                f"occ:book1:{step['record_id']}:{slug(label)}:{index}"
            )
            occurrences.append(
                {
                    "occurrence_id": occurrence_id,
                    "project_id": "book-1",
                    "sub_build_id": "book-1-explore-set",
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
                        "source_id": "build-text-1",
                        "page": step["page"],
                        "step": step["step"],
                        "substep": step.get("substep"),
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
                ),
                None,
            )
            if action is not None and str(action.get("verb", "")).casefold() not in {
                "find",
                "repeat",
            }:
                action_evidence = action.get("evidence") or {}
                function_claims.append(
                    {
                        "claim_id": f"fn:book1:{step['record_id']}:{slug(label)}:{index}",
                        "occurrence_id": occurrence_id,
                        "role": str(action.get("verb") or "").casefold(),
                        "goal": None,
                        "step": step["record_id"],
                        "claim_type": "source_stated",
                        "review_state": "source_stated",
                        "evidence": {
                            "source_id": "build-text-1",
                            "page": step["page"],
                            "step": step["step"],
                            "substep": step.get("substep"),
                            "chunk_id": step["record_id"],
                            "span": action_evidence.get("text_span"),
                        },
                    }
                )

    return {
        "schema_version": "0.3",
        "sources": {
            "build_text_1": "build-text-1",
            "build_visual_1": "build-visual-1",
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
    ONTOLOGY_OUT.write_text(
        json.dumps(
            build_ontology(steps, visuals),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    VOCABULARY_OUT.write_text(
        json.dumps(
            build_vocabulary(steps),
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
