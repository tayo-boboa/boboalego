"""Create derived Session 3 and 4 page-order build diagrams.

Each image-only building-instruction page becomes a ``build_step`` unit and a
``diagram`` unit. The diagram carries the derived placement, action, outcome,
part counts, confidence, evidence, limitations, and review state. Every page is
kept; nothing is source-stated beyond the printed page text.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from bioglow.ingest.ocr_worker import render_pages
from bioglow.supplement_images import parse_part_counts, parse_step_number, sha256_file

ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "docs" / "source" / "First-Inspires" / "First-Inspires"
ONTOLOGY_DIR = ROOT / "data" / "ontology"
BUILD_MAP = ONTOLOGY_DIR / "build-session-map.json"
MEDIA_DIR = Path("data") / "media" / "session-builds"

SOURCES = (
    {
        "source_id": "build-s3-animal-alarm",
        "session_id": "session-3",
        "activity_id": "activity-3-1",
        "outcome_id": "outcome-3-1",
        "title": "Animal Alarm",
        "path": SOURCE_DIR
        / "Extended-Learning-Resources"
        / "animal-alarm-building-instruction-session3.pdf",
        "ontology": ONTOLOGY_DIR / "intro-sessions-1-3-v1.3.json",
    },
    {
        "source_id": "build-s4-treehouse-camp",
        "session_id": "session-4",
        "activity_id": "activity-4-1",
        "outcome_id": "outcome-4-1",
        "title": "Treehouse Camp",
        "path": SOURCE_DIR
        / "Extended-Learning-Resources"
        / "tree-camphouse-building-instruction-session4.pdf",
        "ontology": ONTOLOGY_DIR / "sessions-4-6-7-v1.3.json",
    },
)

INTEGER_PATTERN = re.compile(r"\b(\d{1,3})\b")


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _primary_text(page: Any) -> str:
    return " ".join(page.get_text("text").split())


def _page_step_id(planned: dict[str, Any], page_number: int) -> str:
    for step_id, info in planned.items():
        if int(info.get("page") or 0) == page_number:
            return step_id
    raise ValueError(f"no planned step for page {page_number}")


def _step_label(step_id: str) -> str:
    match = re.search(r"step(\d{1,2})", step_id)
    return match.group(1) if match else ""


def _build_step_unit(
    source: dict[str, Any],
    *,
    step_id: str,
    page_number: int,
    step_number: str,
    page_text: str,
) -> dict[str, Any]:
    return {
        "unit_id": step_id,
        "unit_type": "build_step",
        "source_id": source["source_id"],
        "parent_id": None,
        "locator": {
            "page": page_number,
            "step": step_number,
            "chunk_id": step_id,
        },
        "pedagogical_intent": {
            "primary": "build_code",
            "secondary": [],
            "what": f"Build the {source['title']} page {page_number} assembly.",
            "how": "Show the page and assemble the parts in the order shown.",
            "sequence_role": f"{source['title']} build page {page_number}.",
            "learner_action": "Follow the page with the team.",
            "outcome_ids": [source["outcome_id"]],
            "no_direct_outcome": False,
            "no_direct_outcome_rationale": None,
        },
        "assistant_intents": ["guide_procedure", "locate"],
        "facilitation_moves": [],
        "timing": {},
        "review_state": "needs_review",
        "visual_role": None,
        "visual_message": None,
        "bounds": None,
        "approval_state": "candidate",
        "session_id": source["session_id"],
        "rights_status": "provided",
        "audience": "learner",
        "part_ids": [],
        "part_labels": [],
        "parts_unknown_reason": "part_identity_not_source_stated",
        "ocr_text": page_text,
        "ocr_quality": "flagged",
        "description_method": "vision_assisted",
        "source_page": page_number,
        "uses": [],
    }


def _diagram_unit(
    source: dict[str, Any],
    *,
    step_id: str,
    page_number: int,
    step_number: str,
    page_text: str,
    part_counts: list[str],
    image_path: str,
    image_sha256: str,
    width: float,
    height: float,
) -> dict[str, Any]:
    placement = (
        "Use the orientation shown on the page; the exact placement is derived."
    )
    action = (
        "Assemble the parts shown on this page in the order shown; the exact "
        "action is derived."
    )
    outcome = f"Advance the {source['title']} build shown in the instruction sequence."
    surrounding = f"Page {page_number} of the {source['title']} building instructions."
    if page_text:
        surrounding += f" Printed page text: {page_text}"
    explanation = (
        "Shows the parts and assembly state for this page. Placement, action, "
        "and outcome are derived from the page order and image, not source-stated."
    )
    inference = {
        "placement": placement,
        "action": action,
        "intended_outcome": outcome,
        "part_count_tokens": part_counts,
        "confidence": 0.30,
        "claim_type": "derived",
        "limitations": [
            "Page-level record; step segmentation is not source-stated.",
            "Part identity and candidate IDs are not source-stated.",
            "Placement, action, and outcome are derived and need review.",
        ],
    }
    return {
        "unit_id": f"{step_id}#diagram",
        "unit_type": "diagram",
        "source_id": source["source_id"],
        "parent_id": step_id,
        "locator": {
            "page": page_number,
            "step": step_number,
            "chunk_id": f"{step_id}#diagram",
            "bbox": [0.0, 0.0, width, height],
        },
        "bounds": {"x": 0.0, "y": 0.0, "width": 1.0, "height": 1.0},
        "visual_role": "process",
        "visual_message": outcome,
        "what_it_shows": (
            f"{source['title']} building instruction page {page_number}, step "
            f"{step_number}."
        ),
        "diagram_type": "build_step",
        "part_ids": [],
        "part_labels": [],
        "parts_unknown_reason": "part_identity_not_source_stated",
        "learning_goal_id": source["outcome_id"],
        "source_page": page_number,
        "crop_path": image_path,
        "image_sha256": image_sha256,
        "ocr_text": page_text,
        "ocr_quality": "flagged",
        "description_method": "vision_assisted",
        "pedagogical_intent": {
            "primary": "build_code",
            "secondary": [],
            "what": placement,
            "how": action,
            "sequence_role": f"{source['title']} build page {page_number}.",
            "learner_action": outcome,
            "outcome_ids": [source["outcome_id"]],
            "no_direct_outcome": False,
            "no_direct_outcome_rationale": None,
        },
        "assistant_intents": ["explain", "locate"],
        "facilitation_moves": [],
        "timing": {},
        "review_state": "needs_review",
        "approval_state": "candidate",
        "session_id": source["session_id"],
        "rights_status": "provided",
        "audience": "learner",
        "uses": [
            {
                "use_id": f"{source['source_id']}#p{page_number:03d}",
                "source_id": source["source_id"],
                "locator": {"page": page_number},
                "surrounding_description": surrounding,
                "explanation": explanation,
                "source_ref": {
                    "source_id": source["source_id"],
                    "locator": {"page": page_number},
                    "span": surrounding[:200],
                },
                "derived_inference": inference,
            },
            {
                "use_id": f"{source['session_id']}#{source['activity_id']}",
                "source_id": source["activity_id"],
                "locator": {"page": page_number},
                "surrounding_description": (
                    f"Activity {source['activity_id']} uses the {source['title']} "
                    "building instructions."
                ),
                "explanation": "Supports the session build activity.",
                "source_ref": {
                    "source_id": source["activity_id"],
                    "locator": {"page": page_number},
                    "span": f"{source['title']} build page {page_number}",
                },
            },
        ],
    }


def _visual_link(
    source: dict[str, Any],
    *,
    step_id: str,
    page_number: int,
    step_number: str,
) -> dict[str, Any]:
    return {
        "visual_unit_id": f"{step_id}#diagram",
        "build_step_id": step_id,
        "visual_locator": {
            "page": page_number,
            "step": step_number,
            "chunk_id": f"{step_id}#diagram",
        },
        "build_locator": {
            "page": page_number,
            "step": step_number,
            "chunk_id": step_id,
        },
        "context_kind": "instruction_derived",
        "review_state": "needs_review",
        "evidence": {
            "source_id": source["source_id"],
            "page": page_number,
            "span": f"{source['title']} image-only instruction page {page_number}",
        },
    }


def _chunk_base(
    source: dict[str, Any],
    *,
    chunk_id: str,
    title: str,
    page_number: int,
    step_number: str,
    text: str,
    image_path: str,
    source_hash: str,
    unit_type: str,
) -> dict[str, Any]:
    return {
        "chunk_id": chunk_id,
        "doc_id": source["source_id"],
        "source_path": _relative(source["path"]),
        "source_url": None,
        "doc_type": "pdf_scanned",
        "title": title,
        "session": None,
        "session_id": source["session_id"],
        "sessionless_reason": None,
        "page": page_number,
        "slide": None,
        "step": step_number,
        "row": None,
        "sheet": None,
        "bbox": None,
        "crop_path": image_path,
        "text": text,
        "age_band": "all",
        "visibility": "coach",
        "rights_status": "provided",
        "approved": True,
        "retrieved_at": None,
        "sha256": source_hash,
        "embedding_model": "bge-small-en-v1.5",
        "chunker_version": "1",
        "source_id": source["source_id"],
        "unit_id": chunk_id,
        "unit_type": unit_type,
        "source_kind": "core",
        "authority_role": "build_authority",
        "approval_state": "candidate",
        "review_state": "needs_review",
    }


def _build_chunk(
    source: dict[str, Any],
    *,
    step_id: str,
    page_number: int,
    step_number: str,
    page_text: str,
    image_path: str,
    source_hash: str,
) -> dict[str, Any]:
    body = page_text or "Printed page text is not available."
    text = (
        f"{source['title']} page {page_number} step {step_number}\n{body}"
    )
    return _chunk_base(
        source,
        chunk_id=step_id,
        title=f"{source['title']} — step {step_number}",
        page_number=page_number,
        step_number=step_number,
        text=text,
        image_path=image_path,
        source_hash=source_hash,
        unit_type="build_step",
    )


def _diagram_chunk(
    source: dict[str, Any],
    *,
    diagram: dict[str, Any],
    page_number: int,
    step_number: str,
    image_path: str,
    source_hash: str,
) -> dict[str, Any]:
    inference = diagram["uses"][0]["derived_inference"]
    text = "\n".join(
        [
            diagram["what_it_shows"],
            diagram["visual_message"],
            f"Placement (derived): {inference['placement']}",
            f"Action (derived): {inference['action']}",
            f"Outcome (derived): {inference['intended_outcome']}",
            "Part counts: "
            + (", ".join(inference["part_count_tokens"]) or "none stated"),
        ]
    )
    chunk = _chunk_base(
        source,
        chunk_id=diagram["unit_id"],
        title=f"{source['title']} — step {step_number} diagram",
        page_number=page_number,
        step_number=step_number,
        text=text,
        image_path=image_path,
        source_hash=source_hash,
        unit_type="diagram",
    )
    chunk.update(
        {
            "visual_role": diagram["visual_role"],
            "visual_message": diagram["visual_message"],
            "what_it_shows": diagram["what_it_shows"],
            "diagram_type": diagram["diagram_type"],
            "part_ids": diagram["part_ids"],
            "part_labels": diagram["part_labels"],
            "parts_unknown_reason": diagram["parts_unknown_reason"],
            "bounds": diagram["bounds"],
            "source_page": diagram["source_page"],
            "learning_goal_id": diagram["learning_goal_id"],
        }
    )
    return chunk


def build_source(
    source: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, int], list[dict[str, Any]]]:
    import pymupdf
    ontology_path = Path(source["ontology"])
    ontology = json.loads(ontology_path.read_text(encoding="utf-8"))
    build_map = json.loads(BUILD_MAP.read_text(encoding="utf-8"))
    planned = {
        step_id: info
        for step_id, info in (build_map.get("planned_steps") or {}).items()
        if info.get("session_id") == source["session_id"]
        and info.get("source") == source["source_id"]
    }
    out_dir = ROOT / MEDIA_DIR / source["source_id"]
    rendered = render_pages(source["path"], source["source_id"], out_dir, dpi=120)
    planned_pages = {int(info["page"]): step_id for step_id, info in planned.items()}
    if set(range(1, len(rendered) + 1)) != set(planned_pages):
        raise ValueError(
            f"{source['source_id']}: rendered pages do not match planned pages"
        )

    existing_units = {
        unit["unit_id"]: unit for unit in ontology.get("units", [])
    }
    for unit_id in list(existing_units):
        if unit_id == source["activity_id"]:
            continue
        if unit_id.startswith(source["source_id"] + "#"):
            existing_units.pop(unit_id, None)
    existing_links = [
        link
        for link in ontology.get("visual_context_links", [])
        if not str(link.get("build_step_id", "")).startswith(
            source["source_id"] + "#"
        )
    ]

    document = pymupdf.open(source["path"])  # type: ignore[no-untyped-call]
    diagrams = 0
    steps = 0
    chunks: list[dict[str, Any]] = []
    source_hash = sha256_file(source["path"])
    try:
        for page in rendered:
            page_number = page.page
            page_text = _primary_text(document.load_page(page_number - 1))  # type: ignore[no-untyped-call]
            step_id = _page_step_id(planned, page_number)
            step_number = _step_label(step_id) or str(page_number)
            page_step = parse_step_number(page_text) or int(step_number)
            part_counts = list(parse_part_counts(page_text))
            image_path = _relative(page.png_path)
            image_sha = sha256_file(page.png_path)
            build_unit = _build_step_unit(
                source,
                step_id=step_id,
                page_number=page_number,
                step_number=str(page_step),
                page_text=page_text,
            )
            diagram = _diagram_unit(
                source,
                step_id=step_id,
                page_number=page_number,
                step_number=str(page_step),
                page_text=page_text,
                part_counts=part_counts,
                image_path=image_path,
                image_sha256=image_sha,
                width=page.width,
                height=page.height,
            )
            existing_units[step_id] = build_unit
            existing_units[diagram["unit_id"]] = diagram
            existing_links.append(
                _visual_link(
                    source,
                    step_id=step_id,
                    page_number=page_number,
                    step_number=str(page_step),
                )
            )
            chunks.append(
                _build_chunk(
                    source,
                    step_id=step_id,
                    page_number=page_number,
                    step_number=str(page_step),
                    page_text=page_text,
                    image_path=image_path,
                    source_hash=source_hash,
                )
            )
            chunks.append(
                _diagram_chunk(
                    source,
                    diagram=diagram,
                    page_number=page_number,
                    step_number=str(page_step),
                    image_path=image_path,
                    source_hash=source_hash,
                )
            )
            steps += 1
            diagrams += 1
    finally:
        document.close()  # type: ignore[no-untyped-call]

    ontology["units"] = sorted(
        existing_units.values(), key=lambda item: item["unit_id"]
    )
    ontology["visual_context_links"] = sorted(
        existing_links,
        key=lambda item: (item["build_step_id"], item["visual_unit_id"]),
    )
    ontology_path.write_text(
        json.dumps(ontology, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return ontology, {
        "pages": len(rendered),
        "steps": steps,
        "diagrams": diagrams,
        "links": len(existing_links),
    }, chunks


def main() -> int:
    summaries = []
    all_chunks: list[dict[str, Any]] = []
    for source in SOURCES:
        ontology, summary, chunks = build_source(source)
        summaries.append((source["source_id"], summary))
        all_chunks.extend(chunks)
    chunk_path = ROOT / "data" / "chunks" / "session-builds.jsonl"
    chunk_path.parent.mkdir(parents=True, exist_ok=True)
    chunk_path.write_text(
        "".join(
            json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n"
            for chunk in sorted(all_chunks, key=lambda item: item["chunk_id"])
        ),
        encoding="utf-8",
    )
    for source_id, summary in summaries:
        print(f"{source_id}: {summary}")
    print(f"chunks: {len(all_chunks)} -> {_relative(chunk_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
