"""Index the grades 2-5 supplementary corpus as coach-only chunks.

The teacher Markdown is the canonical text. Each new family yields lesson,
phase, task, and tip chunks. Every derived supplementary build page from the
T-129 annotation becomes one build-activity chunk. The nine aliases point at
existing chunks instead of duplicating text. Nothing is session-linked,
approved, or released.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bioglow.human_verify_clearance import (
    APPROVAL_STATE,
    PUBLICATION,
    REVIEW_STATE,
    RIGHTS_STATUS,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTER = ROOT / "data" / "ontology" / "grades-2-5-corpus-register.json"
DEFAULT_ANNOTATIONS = ROOT / "data" / "ontology" / "supplement-build-annotations.json"
DEFAULT_PAGES = ROOT / "data" / "ontology" / "supplement-build-pages.json"
DEFAULT_PARTS = ROOT / "data" / "ontology" / "supplement-build-parts.json"
DEFAULT_SUBSTITUTIONS = ROOT / "data" / "ontology" / "part-substitutions.json"
DEFAULT_CHUNKS = ROOT / "data" / "chunks" / "supplement-corpus.jsonl"
DEFAULT_MANIFEST = ROOT / "data" / "ontology" / "supplement-index.json"
EMBEDDING_MODEL = "bge-small-en-v1.5"
CHUNKER_VERSION = "1"
MAX_TEXT_CHARS = 1800
SESSIONLESS_REASON = "supplemental"
BOUNDARIES = {
    "approval": "Every chunk is approved for child-facing publication and download.",
    "rights": "Every chunk is rights_status=provided.",
    "visibility": "Every chunk is child-facing.",
    "session": "Every chunk is sessionless with an explicit reason.",
    "images": "Source images are cleared for download through the publication manifest.",
}

HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*)$")
IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\([^)]*\)")
LINK_PATTERN = re.compile(r"\[([^\]]+)\]\([^)]*\)")
URL_PATTERN = re.compile(r"https?://\S+")
BULLET_PATTERN = re.compile(r"^[-*]\s+")
SLUG_PATTERN = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class Section:
    level: int
    title: str
    body: str
    parent: str | None = None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def slugify(value: str) -> str:
    slug = SLUG_PATTERN.sub("-", value.lower()).strip("-")
    return slug or "section"


def clean_markdown(text: str) -> str:
    """Drop remote images and URLs; keep readable prose and bullets."""
    text = IMAGE_PATTERN.sub("[image omitted]", text)
    text = LINK_PATTERN.sub(r"\1", text)
    text = URL_PATTERN.sub("[link omitted]", text)
    lines = [line.rstrip() for line in text.splitlines()]
    cleaned: list[str] = []
    for line in lines:
        if not line.strip():
            if cleaned and cleaned[-1] != "":
                cleaned.append("")
            continue
        cleaned.append(line.strip())
    return "\n".join(cleaned).strip()


def split_text(text: str, max_chars: int = MAX_TEXT_CHARS) -> list[str]:
    if len(text) <= max_chars:
        return [text] if text.strip() else []
    paragraphs = [part.strip() for part in re.split(r"\n{2,}", text) if part.strip()]
    pieces: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if current and len(candidate) > max_chars:
            pieces.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    metadata: dict[str, str] = {}
    end = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = index
            break
        key, separator, value = line.partition(":")
        if separator:
            metadata[key.strip()] = value.strip().strip('"').strip("'")
    if end is None:
        return {}, text
    return metadata, "\n".join(lines[end + 1 :])


def split_sections(body: str) -> list[Section]:
    sections: list[Section] = []
    current_level = 0
    current_title = ""
    current_lines: list[str] = []
    parent_by_level: dict[int, str] = {}

    def flush() -> None:
        if current_level == 0:
            return
        parent = parent_by_level.get(current_level - 1)
        sections.append(
            Section(
                level=current_level,
                title=current_title,
                body="\n".join(current_lines).strip(),
                parent=parent,
            )
        )

    for line in body.splitlines():
        match = HEADING_PATTERN.match(line)
        if match is not None:
            flush()
            current_level = len(match.group(1))
            current_title = match.group(2).strip()
            current_lines = []
            parent_by_level[current_level] = current_title
            for deeper in range(current_level + 1, 7):
                parent_by_level.pop(deeper, None)
        else:
            current_lines.append(line)
    flush()
    return sections


def _task_texts(body: str) -> list[str]:
    tasks: list[str] = []
    for line in body.splitlines():
        if BULLET_PATTERN.match(line):
            task = BULLET_PATTERN.sub("", line).strip()
            if task:
                tasks.append(task)
    if tasks:
        return tasks
    first = next(
        (line.strip() for line in body.splitlines() if line.strip()),
        "",
    )
    return [first] if first else []


def _chunk_metadata(
    *,
    family_id: str,
    path: str,
    title: str,
    source_sha: str,
    source_url: str,
    grade: str,
    supplement_kind: str,
    chunk_id: str,
    unit_id: str,
) -> dict[str, Any]:
    return {
        "chunk_id": chunk_id,
        "doc_id": family_id,
        "source_path": path,
        "source_url": source_url,
        "doc_type": "markdown",
        "title": title,
        "session": None,
        "session_id": None,
        "sessionless_reason": SESSIONLESS_REASON,
        "page": None,
        "slide": None,
        "step": None,
        "row": None,
        "sheet": None,
        "bbox": None,
        "crop_path": None,
        "age_band": "all",
        "source_age": grade,
        "visibility": "kid",
        "rights_status": RIGHTS_STATUS,
        "approved": True,
        "retrieved_at": None,
        "sha256": source_sha,
        "embedding_model": EMBEDDING_MODEL,
        "chunker_version": CHUNKER_VERSION,
        "source_id": family_id,
        "snapshot_id": None,
        "unit_id": unit_id,
        "source_kind": "supplemental",
        "authority_role": "supplemental",
        "approval_state": APPROVAL_STATE,
        "review_state": REVIEW_STATE,
        "child_facing": True,
        "downloadable": True,
        "redistribution": "allowed",
        "source_use": ["curriculum_subject", "coach_practice", "child_activity"],
        "delivery_lane": ["coach_challenge", "child_challenge"],
        "supplement_kind": supplement_kind,
        "corpus_family_id": family_id,
    }


def parse_teacher_markdown(
    path: Path,
    *,
    family_id: str,
    source_path: str | None = None,
) -> list[dict[str, Any]]:
    raw = Path(path).read_text(encoding="utf-8")
    metadata, body = parse_front_matter(raw)
    title = metadata.get("title") or family_id
    grade = metadata.get("grade") or "unknown"
    source_sha = sha256_file(Path(path))
    relative = source_path or Path(path).as_posix()
    sections = split_sections(body)
    chunks: list[dict[str, Any]] = []

    # Lesson chunk: the H1 body (intro) plus readable metadata.
    root_body = next(
        (section.body for section in sections if section.level == 1),
        "",
    )
    intro = clean_markdown(root_body)
    metadata_lines = [
        f"{title}",
        f"Grade: {grade}" if grade else "",
        f"Duration: {metadata.get('duration')}" if metadata.get("duration") else "",
        f"Product: {metadata.get('product')}" if metadata.get("product") else "",
        f"Unit: {metadata.get('unit')}" if metadata.get("unit") else "",
        intro,
    ]
    lesson_text = "\n".join(line for line in metadata_lines if line).strip()
    lesson_meta = _chunk_metadata(
        family_id=family_id,
        path=relative,
        title=f"{title} — Lesson",
        source_sha=source_sha,
        source_url=metadata.get("lesson_url", ""),
        grade=grade,
        supplement_kind="lesson",
        chunk_id=f"{family_id}#lesson",
        unit_id=f"{family_id}#lesson",
    )
    chunks.append({**lesson_meta, "text": lesson_text})

    phase_count = 0
    task_count = 0
    tip_count = 0
    heading_occurrences: dict[str, int] = {}
    for section in sections:
        if section.level != 3:
            continue
        cleaned = clean_markdown(section.body)
        heading = section.title
        heading_slug = slugify(heading)
        occurrence = heading_occurrences.get(heading_slug, 0) + 1
        heading_occurrences[heading_slug] = occurrence
        occurrence_suffix = f"-{occurrence:02d}" if occurrence > 1 else ""
        if section.parent == "Lesson steps":
            phase_count += 1
            phase_key = f"{heading_slug}{occurrence_suffix}"
            pieces = split_text(cleaned)
            for piece_index, piece in enumerate(pieces, start=1):
                suffix = (
                    f"-p{piece_index:02d}" if len(pieces) > 1 else ""
                )
                chunk_id = f"{family_id}#phase-{phase_key}{suffix}"
                phase_meta = _chunk_metadata(
                    family_id=family_id,
                    path=relative,
                    title=f"{title} — {heading}",
                    source_sha=source_sha,
                    source_url=metadata.get("lesson_url", ""),
                    grade=grade,
                    supplement_kind="phase",
                    chunk_id=chunk_id,
                    unit_id=chunk_id,
                )
                chunks.append(
                    {
                        **phase_meta,
                        "text": f"{title} — {heading}\n{piece}".strip(),
                    }
                )
            for task_index, task in enumerate(_task_texts(section.body), start=1):
                task_count += 1
                chunk_id = f"{family_id}#task-{phase_key}-{task_index:02d}"
                task_meta = _chunk_metadata(
                    family_id=family_id,
                    path=relative,
                    title=f"{title} — {heading} task {task_index}",
                    source_sha=source_sha,
                    source_url=metadata.get("lesson_url", ""),
                    grade=grade,
                    supplement_kind="task",
                    chunk_id=chunk_id,
                    unit_id=chunk_id,
                )
                chunks.append(
                    {
                        **task_meta,
                        "text": f"{title} — {heading}\n{clean_markdown(task)}",
                    }
                )
        else:
            tip_count += 1
            chunk_id = f"{family_id}#tip-{heading_slug}{occurrence_suffix}"
            tip_meta = _chunk_metadata(
                family_id=family_id,
                path=relative,
                title=f"{title} — {heading}",
                source_sha=source_sha,
                source_url=metadata.get("lesson_url", ""),
                grade=grade,
                supplement_kind="tip",
                chunk_id=chunk_id,
                unit_id=chunk_id,
            )
            chunks.append(
                {
                    **tip_meta,
                    "text": f"{title} — {heading}\n{cleaned}".strip(),
                }
            )
    deduped: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    for chunk in chunks:
        text = str(chunk["text"])
        if text in seen_texts:
            continue
        seen_texts.add(text)
        deduped.append(chunk)
    return deduped


def build_activity_chunks(
    annotations: dict[str, Any],
) -> list[dict[str, Any]]:
    source_paths = {
        source["source_id"]: source.get("path") or source.get("reason") or ""
        for source in annotations.get("sources", [])
    }
    chunks: list[dict[str, Any]] = []
    for record in annotations.get("records", []):
        source_id = record["source_id"]
        chunk_id = f"{record['record_id']}#build"
        text = "\n".join(
            [
                f"{record['title']} — page {record['source_page']}",
                f"Shows: {record['what_it_shows']}",
                f"Placement (derived): {record['placement']['value']}",
                f"Action (derived): {record['action']['value']}",
                f"Outcome (derived): {record['intended_outcome']['value']}",
                "Part counts: "
                + (", ".join(record.get("part_count_tokens") or []) or "none stated"),
                f"Parts unknown: {record['parts_unknown_reason']}",
                f"Review: {record['review_state']}; rights: {record['rights_status']}",
            ]
        )
        chunks.append(
            {
                **_chunk_metadata(
                    family_id=source_id,
                    path=source_paths.get(source_id, ""),
                    title=f"{record['title']} — page {record['source_page']}",
                    source_sha=record.get("image_sha256") or "",
                    source_url="",
                    grade="unknown",
                    supplement_kind="build_activity",
                    chunk_id=chunk_id,
                    unit_id=record["record_id"],
                ),
                "source_id": source_id,
                "doc_type": "pdf",
                "tier": record["tier"],
                "unit_type": record["unit_type"],
                "visual_role": record.get("visual_role"),
                "diagram_type": record.get("diagram_type"),
                "what_it_shows": record.get("what_it_shows"),
                "part_labels": record.get("part_labels") or [],
                "parts_unknown_reason": record.get("parts_unknown_reason"),
                "crop_path": record.get("crop_path"),
                "bounds": record.get("bounds"),
                "source_page": record.get("source_page"),
                "part_count_tokens": record.get("part_count_tokens") or [],
                "text": text,
            }
        )
    return sorted(chunks, key=lambda item: item["chunk_id"])


def _join_values(values: list[str], limit: int = 8) -> str:
    if not values:
        return "none"
    shown = values[:limit]
    suffix = f"; +{len(values) - limit} more" if len(values) > limit else ""
    return "; ".join(shown) + suffix


def build_semantic_page_chunks(pages: dict[str, Any]) -> list[dict[str, Any]]:
    """One coach-only semantic chunk per human-verify page or step record."""
    chunks: list[dict[str, Any]] = []
    for build in pages.get("builds", []):
        build_id = str(build["build_id"])
        for record in build.get("pages", []):
            provenance = record.get("provenance") or {}
            pieces = [
                " ".join(
                    part
                    for part in (
                        f"{piece.get('quantity')}x" if piece.get("quantity") else "",
                        str(piece.get("label") or ""),
                        f"[{piece.get('candidate_design_id')}]"
                        if piece.get("candidate_design_id")
                        else "",
                        f"({piece.get('confidence')})" if piece.get("confidence") else "",
                    )
                    if part
                )
                for piece in record.get("pieces_needed") or []
            ]
            orientation = record.get("orientation") or {}
            action = record.get("spatial_action") or {}
            verification = [
                check.get("text", "")
                for check in record.get("verification_checks") or []
            ]
            safety = [
                check.get("text", "")
                for check in record.get("safety_checks") or []
            ]
            lines = [
                (
                    f"{record['record_id']} — {build.get('title', build_id)} — "
                    f"{record.get('title', '')}"
                ),
                (
                    f"Build: {build.get('title', build_id)}; "
                    f"record type: {record.get('record_type')}; "
                    f"step: {record.get('step') or 'none'}"
                ),
                (
                    f"Guide: {provenance.get('guide_path')}; "
                    f"PDF page: {provenance.get('pdf_page')}; "
                    f"printed page: {provenance.get('printed_page')}"
                ),
                f"Parts: {_join_values(pieces)}",
                (
                    "Visual: "
                    f"{record.get('visual_representation', {}).get('what_it_shows', '')}; "
                    f"view: {orientation.get('view_type', 'unknown')}"
                ),
                f"Orientation: {orientation.get('raw_text', '')}",
                (
                    "Actions: "
                    f"{', '.join(action.get('actions') or []) or 'none'}; "
                    f"instructions: {_join_values(action.get('instructions') or [])}"
                ),
                f"Verification: {_join_values(verification)}",
                f"Safety: {_join_values(safety)}",
            ]
            inventory_rows = record.get("inventory_rows") or []
            if inventory_rows:
                lines.append(
                    "Inventory: "
                    f"{len(inventory_rows)} rows; sample: "
                    + _join_values(
                        [
                            f"{row.get('quantity')}x {row.get('element_id')} "
                            f"{row.get('description')}"
                            for row in inventory_rows[:8]
                        ]
                    )
                )
            lines.append(
                f"Claim: {record.get('claim_type')}; "
                f"review: {record.get('review_state')}; "
                f"rights: {record.get('rights_status')}; coach-only"
            )
            text = "\n".join(line for line in lines if line.strip())
            pieces_text = split_text(text)
            for index, piece in enumerate(pieces_text, start=1):
                suffix = f"-p{index:02d}" if len(pieces_text) > 1 else ""
                chunk_id = f"{record['record_id']}#semantic{suffix}"
                chunks.append(
                    {
                        **_chunk_metadata(
                            family_id=build_id,
                            path=str(provenance.get("guide_path") or ""),
                            title=f"{build.get('title', build_id)} — {record.get('title', '')}",
                            source_sha="",
                            source_url="",
                            grade="unknown",
                            supplement_kind="build_semantic",
                            chunk_id=chunk_id,
                            unit_id=str(record["record_id"]),
                        ),
                        "build_id": build_id,
                        "record_id": record["record_id"],
                        "build_page": provenance.get("printed_page"),
                        "step": record.get("step"),
                        "claim_type": record.get("claim_type"),
                        "part_labels": [
                            str(piece.get("label") or "")
                            for piece in record.get("pieces_needed") or []
                        ],
                        "text": piece,
                    }
                )
    return sorted(chunks, key=lambda item: item["chunk_id"])


def build_part_candidate_chunks(parts: dict[str, Any]) -> list[dict[str, Any]]:
    """One coach-only chunk per normalized part-candidate row."""
    chunks: list[dict[str, Any]] = []
    counters: dict[str, int] = defaultdict(int)
    for row in parts.get("rows", []):
        build_id = str(row.get("build_id") or row.get("build_name") or "unknown")
        counters[build_id] += 1
        row_number = counters[build_id]
        chunk_id = f"{build_id}#part-{row_number:03d}"
        text = "\n".join(
            [
                f"Part candidate {build_id} #{row_number:03d} — {row.get('visual_piece')}",
                (
                    f"Build: {row.get('build_name')}; page: {row.get('page')}; "
                    f"quantity: {row.get('quantity')}"
                ),
                (
                    f"Candidate: {row.get('candidate_design_id') or 'unresolved'} "
                    f"{row.get('candidate_name') or ''}; "
                    f"colour: {row.get('candidate_colour') or 'unknown'}"
                ),
                (
                    f"Confidence: {row.get('confidence')} "
                    f"({row.get('confidence_band')}, {row.get('confidence_score')})"
                ),
                f"Note: {row.get('note') or 'none'}",
                (
                    f"Review: {row.get('review_state')}; "
                    f"rights: {row.get('rights_status')}; coach-only"
                ),
            ]
        )
        chunks.append(
            {
                **_chunk_metadata(
                    family_id=build_id,
                    path="data/ontology/supplement-build-parts.json",
                    title=f"{row.get('build_name')} — {row.get('visual_piece')}",
                    source_sha="",
                    source_url="",
                    grade="unknown",
                    supplement_kind="part_candidate",
                    chunk_id=chunk_id,
                    unit_id=chunk_id,
                ),
                "build_id": build_id,
                "build_page": row.get("page"),
                "candidate_design_id": row.get("candidate_design_id"),
                "confidence": row.get("confidence"),
                "confidence_band": row.get("confidence_band"),
                "text": text,
            }
        )
    return sorted(chunks, key=lambda item: item["chunk_id"])


def build_substitution_chunks(
    substitutions: dict[str, Any],
) -> list[dict[str, Any]]:
    """One coach-only chunk per part card, grouped by substitute relation."""
    chunks: list[dict[str, Any]] = []
    relation_order = (
        "function_preserving",
        "function_approximating",
        "representation_only",
    )
    relation_labels = {
        "function_preserving": "Function-preserving",
        "function_approximating": "Function-approximating",
        "representation_only": "Representation-only",
    }
    for card in substitutions.get("parts", []):
        part_id = str(card["part_id"])
        grouped: dict[tuple[str, str], list[str]] = defaultdict(list)
        for edge in card.get("substitutes", []):
            bucket = (
                "in_curriculum"
                if edge.get("availability") == "in_curriculum"
                else "replacement"
            )
            grouped[(bucket, str(edge["relation"]))].append(
                str(edge.get("to_part_id") or edge.get("to_label") or "")
            )
        lines = [
            f"Part card {part_id} — {card.get('part_name')}",
            f"What it is: {card.get('what_it_is')}",
            f"Main role: {card.get('main_role')}",
            "Curriculum parts first:",
        ]
        for relation in relation_order:
            options = grouped.get(("in_curriculum", relation)) or []
            if options:
                lines.append(
                    f"{relation_labels[relation]}: {_join_values(options)}"
                )
        lines.append("Replacement ideas if none of those fit:")
        for relation in relation_order:
            options = grouped.get(("replacement", relation)) or []
            if options:
                lines.append(
                    f"{relation_labels[relation]}: {_join_values(options)}"
                )
        lines.extend(
            [
                "A coach must confirm the substitute. No substitution is "
                "automatic; fit, function, and rights are not approved.",
                (
                    f"Review: {card.get('review_state')}; "
                    f"rights: {card.get('rights_status')}; coach-only"
                ),
            ]
        )
        text = "\n".join(lines)
        pieces = split_text(text)
        for index, piece in enumerate(pieces, start=1):
            suffix = f"-p{index:02d}" if len(pieces) > 1 else ""
            chunk_id = f"part-card:{part_id}#substitutes{suffix}"
            chunks.append(
                {
                    **_chunk_metadata(
                        family_id=part_id,
                        path="data/ontology/part-substitutions.json",
                        title=f"Substitutes for {part_id} — {card.get('part_name')}",
                        source_sha="",
                        source_url="",
                        grade="unknown",
                        supplement_kind="part_substitution",
                        chunk_id=chunk_id,
                        unit_id=f"part-card:{part_id}",
                    ),
                    "part_id": part_id,
                    "part_name": card.get("part_name"),
                    "text": piece,
                }
            )
    return sorted(chunks, key=lambda item: item["chunk_id"])


def _existing_chunk_ids(chunks_dir: Path, *, exclude: Path | None = None) -> list[str]:
    ids: list[str] = []
    for path in sorted(chunks_dir.glob("*.jsonl")):
        if exclude is not None and path.resolve() == exclude.resolve():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                ids.append(str(json.loads(line)["chunk_id"]))
    return ids


def link_aliases(
    register: dict[str, Any],
    *,
    build_chunks: list[dict[str, Any]],
    corpus_chunks: list[dict[str, Any]],
    existing_ids: list[str],
) -> list[dict[str, Any]]:
    build_ids_by_source: dict[str, list[str]] = defaultdict(list)
    for chunk in build_chunks:
        build_ids_by_source[str(chunk["source_id"])].append(str(chunk["chunk_id"]))
    corpus_ids_by_family: dict[str, list[str]] = defaultdict(list)
    for chunk in corpus_chunks:
        corpus_ids_by_family[str(chunk["doc_id"])].append(str(chunk["chunk_id"]))

    aliases: list[dict[str, Any]] = []
    for alias in register.get("aliases", []):
        family_id = str(alias["family_id"])
        linked: set[str] = set()
        for target in alias.get("alias_of", []):
            target = str(target)
            if target.startswith("ELR-"):
                linked.update(build_ids_by_source.get(target, []))
                linked.update(corpus_ids_by_family.get(target, []))
            elif target.startswith("build-"):
                linked.update(
                    chunk_id for chunk_id in existing_ids if chunk_id.startswith(target)
                )
                linked.update(
                    chunk_id
                    for chunk_id in corpus_ids_by_family.get(target, [])
                )
            else:
                linked.update(corpus_ids_by_family.get(target, []))
        aliases.append(
            {
                "family_id": family_id,
                "title": alias.get("title"),
                "alias_of": list(alias.get("alias_of", [])),
                "linked_chunk_ids": sorted(linked),
                "linked_chunk_count": len(linked),
                "link_status": "linked" if linked else "target_not_indexed",
                "reason": None
                if linked
                else "The alias target has no indexed chunks yet.",
                "blocking_ticket": None
                if linked
                else (
                    "#138"
                    if family_id in {"CORPUS-062", "CORPUS-063"}
                    else "supplement source extraction"
                ),
                "rights_state": alias.get("rights_state", "pending"),
                "review_state": alias.get("review_state", "needs_review"),
            }
        )
    return aliases


def build_supplement_index(
    *,
    register_path: Path = DEFAULT_REGISTER,
    annotations_path: Path = DEFAULT_ANNOTATIONS,
    pages_path: Path | None = DEFAULT_PAGES,
    parts_path: Path | None = DEFAULT_PARTS,
    substitutions_path: Path | None = DEFAULT_SUBSTITUTIONS,
    chunks_dir: Path = ROOT / "data" / "chunks",
    chunk_path: Path = DEFAULT_CHUNKS,
    manifest_path: Path = DEFAULT_MANIFEST,
) -> dict[str, Any]:
    register = json.loads(Path(register_path).read_text(encoding="utf-8"))
    annotations = json.loads(Path(annotations_path).read_text(encoding="utf-8"))
    corpus_chunks: list[dict[str, Any]] = []
    family_summaries: list[dict[str, Any]] = []
    for family in register.get("families", []):
        markdown = next(
            (
                variant
                for variant in family.get("variants", [])
                if variant.get("kind") == "teacher_markdown"
            ),
            None,
        )
        if markdown is None:
            family_summaries.append(
                {
                    "family_id": family["family_id"],
                    "status": "missing_markdown",
                    "chunks": 0,
                }
            )
            continue
        path = ROOT / str(markdown["path"])
        if not path.is_file():
            family_summaries.append(
                {
                    "family_id": family["family_id"],
                    "status": "missing_file",
                    "chunks": 0,
                }
            )
            continue
        chunks = parse_teacher_markdown(
            path,
            family_id=str(family["family_id"]),
            source_path=str(markdown["path"]),
        )
        corpus_chunks.extend(chunks)
        kinds = defaultdict(int)
        for chunk in chunks:
            kinds[str(chunk["supplement_kind"])] += 1
        family_summaries.append(
            {
                "family_id": family["family_id"],
                "title": family.get("title"),
                "status": "indexed",
                "chunks": len(chunks),
                "lesson": kinds["lesson"],
                "phase": kinds["phase"],
                "task": kinds["task"],
                "tip": kinds["tip"],
            }
        )

    build_chunks = build_activity_chunks(annotations)
    semantic_chunks: list[dict[str, Any]] = []
    if pages_path is not None and Path(pages_path).is_file():
        semantic_chunks.extend(
            build_semantic_page_chunks(
                json.loads(Path(pages_path).read_text(encoding="utf-8"))
            )
        )
    if parts_path is not None and Path(parts_path).is_file():
        semantic_chunks.extend(
            build_part_candidate_chunks(
                json.loads(Path(parts_path).read_text(encoding="utf-8"))
            )
        )
    if substitutions_path is not None and Path(substitutions_path).is_file():
        semantic_chunks.extend(
            build_substitution_chunks(
                json.loads(Path(substitutions_path).read_text(encoding="utf-8"))
            )
        )
    existing_ids = _existing_chunk_ids(chunks_dir, exclude=chunk_path)
    aliases = link_aliases(
        register,
        build_chunks=build_chunks,
        corpus_chunks=corpus_chunks,
        existing_ids=existing_ids,
    )
    all_chunks = sorted(
        [*corpus_chunks, *build_chunks, *semantic_chunks],
        key=lambda item: item["chunk_id"],
    )
    chunk_ids = [str(chunk["chunk_id"]) for chunk in all_chunks]
    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("duplicate supplement chunk_id")

    kind_counts: dict[str, int] = defaultdict(int)
    for chunk in all_chunks:
        kind_counts[str(chunk["supplement_kind"])] += 1
    sessionless = all(
        chunk.get("session") is None
        and chunk.get("session_id") is None
        and chunk.get("sessionless_reason") == SESSIONLESS_REASON
        for chunk in all_chunks
    )
    child_facing = all(
        chunk.get("visibility") == "kid" for chunk in all_chunks
    )
    rights_cleared = all(
        chunk.get("rights_status") == "provided" for chunk in all_chunks
    )

    write_chunks(all_chunks, chunk_path)
    manifest = {
        "schema_version": "1.0",
        "artifact_id": "supplement-index",
        "register_id": register.get("register_id"),
        "chunk_file": (
            chunk_path.relative_to(ROOT).as_posix()
            if chunk_path.is_relative_to(ROOT)
            else chunk_path.as_posix()
        ),
        "chunk_id_hash": hashlib.sha256(
            "\n".join(chunk_ids).encode("utf-8")
        ).hexdigest(),
        "chunk_ids": chunk_ids,
        "families": family_summaries,
        "aliases": aliases,
        "summary": {
            "families": len(register.get("families", [])),
            "families_indexed": sum(
                1 for item in family_summaries if item["status"] == "indexed"
            ),
            "aliases": len(aliases),
            "aliases_linked": sum(
                1 for item in aliases if item["link_status"] == "linked"
            ),
            "aliases_pending": sum(
                1 for item in aliases if item["link_status"] != "linked"
            ),
            "lesson_chunks": kind_counts["lesson"],
            "phase_chunks": kind_counts["phase"],
            "task_chunks": kind_counts["task"],
            "tip_chunks": kind_counts["tip"],
            "build_activity_chunks": kind_counts["build_activity"],
            "build_semantic_chunks": kind_counts["build_semantic"],
            "part_candidate_chunks": kind_counts["part_candidate"],
            "part_substitution_chunks": kind_counts["part_substitution"],
            "total_chunks": len(all_chunks),
            "sessionless": sessionless,
            "child_facing": child_facing,
            "coach_only": False,
            "rights_cleared": rights_cleared,
            "rights_pending": not rights_cleared,
            "downloadable": True,
            "redistribution": "allowed",
        },
        "publication": PUBLICATION,
        "boundaries": BOUNDARIES,
    }
    Path(manifest_path).parent.mkdir(parents=True, exist_ok=True)
    Path(manifest_path).write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def write_chunks(chunks: list[dict[str, Any]], path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        "".join(
            json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n"
            for chunk in chunks
        ),
        encoding="utf-8",
    )
