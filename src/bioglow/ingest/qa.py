"""Ingestion QA gates and atomic publish for link and chunk artifacts."""

from __future__ import annotations

import hashlib
import json
import os
import time
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MANIFEST_SCHEMA_VERSION = "1"
EXPECTED_UNIQUE_FILES = 32
EXPECTED_DUPLICATE_GROUPS = 1
CHUNK_COUNT_MIN = 1000
CHUNK_COUNT_MAX = 2000
DUPLICATE_TEXT_PCT_LIMIT = 1.0
CITATION_LOCATOR_KEYS = (
    "page",
    "slide",
    "step",
    "row",
    "start",
    "source_url",
    "timestamp",
    "sheet",
)
MANIFEST_KINDS = frozenset({"pdf", "pdf_scanned", "pptx", "xlsx", "video"})

LINK_STATUSES = {"pending", "approved", "rejected", "failed", "skipped"}
LINK_DOMAIN_CLASSES = {
    "first",
    "lego",
    "youtube",
    "book_retail",
    "other",
    "unsupported",
}
LINK_RESOURCE_TYPES = {
    "web_page",
    "video",
    "book",
    "tool",
    "worksheet",
    "lesson_plan",
    "training",
    "other",
    "unknown",
}
LINK_TOPIC_IDS = {
    "animals",
    "biodiversity",
    "camouflage",
    "careers",
    "coding",
    "core_values",
    "design",
    "education",
    "engineering",
    "event_preparation",
    "habitats",
    "inclusion",
    "innovation",
    "impact",
    "plants",
    "rainforest",
    "research_tools",
    "sensors",
    "team_model",
    "teamwork",
}
LINK_TAXONOMY_STATES = {"classified", "needs_review", "uncategorized"}
LINK_RECORD_FIELDS = {
    "link_id",
    "source_url",
    "canonical_url",
    "domain_class",
    "page",
    "bbox",
    "section",
    "anchor_text",
    "title",
    "content_sha256",
    "rights_status",
    "resource_type",
    "session_ids",
    "topic_ids",
    "taxonomy_state",
    "taxonomy_evidence",
    "status",
    "approved",
    "review_state",
    "chunk_id",
}
LINK_CHUNK_FIELDS = {
    "chunk_id",
    "doc_id",
    "source_url",
    "doc_type",
    "title",
    "rights_status",
    "approved",
    "review_state",
    "visibility",
    "link_schema_version",
    "link_status",
    "link_domain_class",
    "link_retrieval_date",
    "link_section",
    "link_skip_reason",
    "link_anchor_text",
    "link_title",
    "link_content_sha256",
    "link_rights_status",
    "link_resource_type",
    "link_session_ids",
    "link_topic_ids",
    "link_taxonomy_state",
    "link_taxonomy_evidence",
}


@dataclass(frozen=True)
class QaGate:
    id: str
    passed: bool
    detail: str
    applicable: bool = True


@dataclass(frozen=True)
class LinkQaResult:
    gates: tuple[QaGate, ...]
    link_count: int
    chunk_count: int


@dataclass(frozen=True)
class PublishResult:
    published: bool
    path: Path | None
    reason: str


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _gate(identifier: str, problems: Sequence[str]) -> QaGate:
    return QaGate(
        identifier,
        not problems,
        "ok" if not problems else "; ".join(sorted(set(problems))),
    )


def evaluate_link_gates(
    records: Sequence[Mapping[str, Any]],
    chunks: Sequence[Mapping[str, Any]],
) -> LinkQaResult:
    """Validate link record/chunk schema, taxonomy, and approval visibility."""
    schema_problems: list[str] = []
    taxonomy_problems: list[str] = []
    approval_problems: list[str] = []
    records_by_id = {
        str(record.get("link_id")): record
        for record in records
        if record.get("link_id")
    }

    for record in records:
        missing = LINK_RECORD_FIELDS.difference(record)
        if missing:
            schema_problems.append(
                f"{record.get('link_id')}: missing {', '.join(sorted(missing))}"
            )
        status = str(record.get("status", ""))
        domain = str(record.get("domain_class", ""))
        if status not in LINK_STATUSES:
            taxonomy_problems.append(
                f"{record.get('link_id')}: invalid status {status!r}"
            )
        if domain not in LINK_DOMAIN_CLASSES:
            taxonomy_problems.append(
                f"{record.get('link_id')}: invalid domain_class {domain!r}"
            )
        resource_type = str(record.get("resource_type", ""))
        if resource_type not in LINK_RESOURCE_TYPES:
            taxonomy_problems.append(
                f"{record.get('link_id')}: invalid resource_type {resource_type!r}"
            )
        session_ids = record.get("session_ids")
        if not isinstance(session_ids, list) or any(
            not isinstance(session, int) or not 1 <= session <= 10
            for session in session_ids
        ):
            taxonomy_problems.append(
                f"{record.get('link_id')}: session_ids must be a list of session IDs 1-10"
            )
        topic_ids = record.get("topic_ids")
        if not isinstance(topic_ids, list) or any(
            topic not in LINK_TOPIC_IDS for topic in topic_ids
        ):
            taxonomy_problems.append(
                f"{record.get('link_id')}: topic_ids contains an unknown topic"
            )
        taxonomy_state = str(record.get("taxonomy_state", ""))
        if taxonomy_state not in LINK_TAXONOMY_STATES:
            taxonomy_problems.append(
                f"{record.get('link_id')}: invalid taxonomy_state {taxonomy_state!r}"
            )
        taxonomy_evidence = record.get("taxonomy_evidence")
        if taxonomy_state == "classified" and not isinstance(taxonomy_evidence, Mapping):
            taxonomy_problems.append(
                f"{record.get('link_id')}: classified taxonomy requires evidence"
            )
        if not str(record.get("section", "")).strip():
            taxonomy_problems.append(f"{record.get('link_id')}: empty section")
        approved = record.get("approved")
        if status == "approved" and approved is not True:
            approval_problems.append(
                f"{record.get('link_id')}: approved status without approved=true"
            )
        if status != "approved" and approved is True:
            approval_problems.append(
                f"{record.get('link_id')}: non-approved status marked approved"
            )

    for chunk in chunks:
        missing = LINK_CHUNK_FIELDS.difference(chunk)
        if missing:
            schema_problems.append(
                f"{chunk.get('chunk_id')}: missing {', '.join(sorted(missing))}"
            )
        if chunk.get("doc_type") != "link":
            taxonomy_problems.append(
                f"{chunk.get('chunk_id')}: doc_type must be 'link'"
            )
        if chunk.get("visibility") != "coach":
            approval_problems.append(
                f"{chunk.get('chunk_id')}: link visibility must be coach-only"
            )
        matched_record = records_by_id.get(str(chunk.get("doc_id")))
        if matched_record is None:
            schema_problems.append(
                f"{chunk.get('chunk_id')}: no matching link record"
            )
            continue
        if chunk.get("chunk_id") != matched_record.get("chunk_id"):
            schema_problems.append(
                f"{chunk.get('chunk_id')}: chunk_id differs from record"
            )
        if chunk.get("source_url") != matched_record.get("canonical_url"):
            schema_problems.append(
                f"{chunk.get('chunk_id')}: source_url differs from canonical_url"
            )
        if chunk.get("link_status") != matched_record.get("status"):
            schema_problems.append(
                f"{chunk.get('chunk_id')}: link_status differs from record"
            )
        if chunk.get("link_domain_class") != matched_record.get("domain_class"):
            schema_problems.append(
                f"{chunk.get('chunk_id')}: link_domain_class differs from record"
            )
        for chunk_field, record_field in (
            ("link_resource_type", "resource_type"),
            ("link_session_ids", "session_ids"),
            ("link_topic_ids", "topic_ids"),
            ("link_taxonomy_state", "taxonomy_state"),
            ("link_taxonomy_evidence", "taxonomy_evidence"),
            ("link_title", "title"),
            ("link_content_sha256", "content_sha256"),
            ("link_rights_status", "rights_status"),
            ("link_anchor_text", "anchor_text"),
        ):
            if chunk.get(chunk_field) != matched_record.get(record_field):
                schema_problems.append(
                    f"{chunk.get('chunk_id')}: {chunk_field} differs from link record"
                )
        if chunk.get("approved") != matched_record.get("approved"):
            approval_problems.append(
                f"{chunk.get('chunk_id')}: approval differs from record"
            )
        if chunk.get("approved") is True and chunk.get("visibility") == "kid":
            approval_problems.append(
                f"{chunk.get('chunk_id')}: approved link visible to kid retrieval"
            )

    gates = (
        _gate("link_schema", schema_problems),
        _gate("link_taxonomy", taxonomy_problems),
        _gate("link_approval", approval_problems),
    )
    return LinkQaResult(gates, len(records), len(chunks))


def _normalize_chunk_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = "".join(
        character if character.isalnum() else " "
        for character in normalized
    )
    return " ".join(normalized.split())


def chunk_fingerprint(chunks: Sequence[Mapping[str, Any]]) -> str:
    """Return a deterministic fingerprint of chunk IDs and normalized text."""
    digest = hashlib.sha256()
    for chunk in sorted(
        chunks, key=lambda item: str(item.get("chunk_id", ""))
    ):
        digest.update(str(chunk.get("chunk_id", "")).encode("utf-8"))
        digest.update(b"\0")
        digest.update(
            _normalize_chunk_text(str(chunk.get("text", ""))).encode("utf-8")
        )
        digest.update(b"\n")
    return digest.hexdigest()


def evaluate_manifest_gate(
    manifest: Mapping[str, Any] | None,
) -> QaGate:
    """Validate manifest counts, duplicate groups, and source classification."""
    if not manifest:
        return QaGate(
            "manifest_reconciliation", False, "manifest.json is missing"
        )
    problems: list[str] = []
    if str(manifest.get("schema_version", "")) != MANIFEST_SCHEMA_VERSION:
        problems.append("unexpected manifest schema_version")
    files = [
        item for item in manifest.get("files", []) if isinstance(item, Mapping)
    ]
    stats = manifest.get("stats")
    if not isinstance(stats, Mapping):
        stats = {}
        problems.append("manifest stats is missing")
    groups = manifest.get("duplicate_groups")
    if not isinstance(groups, Mapping):
        groups = {}
        problems.append("duplicate_groups is missing")
    duplicate_files = [
        item for item in files if item.get("duplicate_of")
    ]
    unique_count = len(files) - len(duplicate_files)
    if unique_count != EXPECTED_UNIQUE_FILES:
        problems.append(
            f"unique files {unique_count} != {EXPECTED_UNIQUE_FILES}"
        )
    if len(groups) != EXPECTED_DUPLICATE_GROUPS:
        problems.append(
            f"duplicate groups {len(groups)} != {EXPECTED_DUPLICATE_GROUPS}"
        )
    if int(stats.get("file_count") or 0) != len(files):
        problems.append("stats.file_count does not match files")
    if int(stats.get("duplicate_file_count") or 0) != len(duplicate_files):
        problems.append("stats.duplicate_file_count does not match files")
    if int(stats.get("duplicate_group_count") or 0) != len(groups):
        problems.append("stats.duplicate_group_count does not match groups")
    for item in files:
        path = str(item.get("path", ""))
        kind = str(item.get("kind", ""))
        if not path.strip():
            problems.append("file with empty path")
        if kind not in MANIFEST_KINDS:
            problems.append(f"{path}: unclassified kind {kind!r}")
        if not str(item.get("sha256", "")).strip():
            problems.append(f"{path}: missing sha256")
    return _gate("manifest_reconciliation", problems)


def evaluate_chunk_gates(
    manifest: Mapping[str, Any] | None,
    chunks: Sequence[Mapping[str, Any]],
) -> tuple[list[QaGate], dict[str, Any]]:
    """Evaluate coverage, citations, emptiness, duplicates, size, approval."""
    files = [
        item
        for item in (manifest or {}).get("files", [])
        if isinstance(item, Mapping)
    ]
    unique_paths = {
        str(item.get("path", ""))
        for item in files
        if item.get("path") and not item.get("duplicate_of")
    }
    chunk_paths = {
        str(chunk.get("source_path", ""))
        for chunk in chunks
        if chunk.get("source_path")
    }
    missing_docs = sorted(unique_paths - chunk_paths)
    coverage_gate = _gate(
        "chunk_coverage",
        [f"missing chunk for {path}" for path in missing_docs],
    )
    citation_missing = [
        str(chunk.get("chunk_id", ""))
        for chunk in chunks
        if not any(
            chunk.get(key) not in (None, "", [])
            for key in CITATION_LOCATOR_KEYS
        )
    ]
    citation_gate = _gate(
        "citation_completeness",
        [f"{chunk_id}: missing locator" for chunk_id in citation_missing],
    )
    empty_ids = [
        str(chunk.get("chunk_id", ""))
        for chunk in chunks
        if not str(chunk.get("text", "")).strip()
    ]
    empty_gate = _gate(
        "empty_chunks", [f"{chunk_id}: empty text" for chunk_id in empty_ids]
    )
    normalized = [
        _normalize_chunk_text(str(chunk.get("text", "")))
        for chunk in chunks
        if str(chunk.get("text", "")).strip()
    ]
    counts: dict[str, int] = {}
    for text in normalized:
        counts[text] = counts.get(text, 0) + 1
    duplicate_count = sum(count - 1 for count in counts.values() if count > 1)
    duplicate_pct = (
        100.0 * duplicate_count / len(normalized) if normalized else 0.0
    )
    duplicate_gate = _gate(
        "duplicate_chunks",
        (
            []
            if duplicate_pct < DUPLICATE_TEXT_PCT_LIMIT
            else [
                f"duplicate text {duplicate_pct:.2f}% "
                f">= {DUPLICATE_TEXT_PCT_LIMIT:.2f}%"
            ]
        ),
    )
    chunk_count_gate = _gate(
        "chunk_count",
        (
            []
            if CHUNK_COUNT_MIN <= len(chunks) <= CHUNK_COUNT_MAX
            else [
                f"chunk count {len(chunks)} outside "
                f"{CHUNK_COUNT_MIN}-{CHUNK_COUNT_MAX}"
            ]
        ),
    )
    unapproved_kid = [
        str(chunk.get("chunk_id", ""))
        for chunk in chunks
        if chunk.get("visibility") == "kid" and chunk.get("approved") is not True
    ]
    approval_gate = _gate(
        "approval_state",
        [
            f"{chunk_id}: unapproved kid-visible chunk"
            for chunk_id in unapproved_kid
        ],
    )
    stats = {
        "chunk_count": len(chunks),
        "empty_chunk_count": len(empty_ids),
        "duplicate_chunk_count": duplicate_count,
        "duplicate_chunk_pct": round(duplicate_pct, 4),
        "citation_missing_count": len(citation_missing),
        "coverage_missing_docs": missing_docs,
        "unapproved_kid_chunk_count": len(unapproved_kid),
        "chunk_fingerprint": chunk_fingerprint(chunks),
    }
    return (
        [
            coverage_gate,
            citation_gate,
            empty_gate,
            duplicate_gate,
            chunk_count_gate,
            approval_gate,
        ],
        stats,
    )


def evaluate_ocr_gate(
    data_dir: Path,
) -> tuple[QaGate, list[dict[str, Any]]]:
    pages: list[dict[str, Any]] = []
    for page_path in sorted(
        (data_dir / "raw").glob("build-visual-*/page-*.json")
    ):
        try:
            page = json.loads(page_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(page, dict):
            pages.append(page)
    if not pages:
        return (
            QaGate(
                "ocr_confidence",
                True,
                "not applicable: no OCR page records",
                applicable=False,
            ),
            [],
        )
    flagged = [
        page
        for page in pages
        if page.get("low_confidence")
        or float(page.get("mean_confidence") or 0.0) < 0.80
    ]
    problems = [
        f"{page.get('doc_id')} page {page.get('page')}: "
        f"confidence {page.get('mean_confidence')}"
        for page in flagged
    ]
    flagged_pages = [
        {
            "doc_id": page.get("doc_id"),
            "page": page.get("page"),
            "flags": page.get("flags", []),
        }
        for page in flagged
    ]
    return _gate("ocr_confidence", problems), flagged_pages


def evaluate_link_fetch_gate(
    records: Sequence[Mapping[str, Any]],
) -> QaGate:
    if not records:
        return QaGate(
            "link_fetch",
            True,
            "not applicable: no link records",
            applicable=False,
        )
    missing = [
        str(record.get("link_id", ""))
        for record in records
        if str(record.get("status", "")) not in LINK_STATUSES
    ]
    return _gate(
        "link_fetch",
        [f"{link_id}: missing recorded fetch status" for link_id in missing],
    )


def evaluate_step_detection_gate(data_dir: Path) -> QaGate:
    reports = sorted(
        (data_dir / "reports").glob("eval-*.json"),
        key=lambda path: path.name,
    )
    if not reports:
        return QaGate(
            "step_detection",
            False,
            "no build-step QA evaluation report found",
        )
    try:
        report = json.loads(reports[-1].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return QaGate(
            "step_detection", False, f"unreadable evaluation report: {exc}"
        )
    metrics = report.get("metrics", {})
    step = metrics.get("step_detection", {}) if isinstance(metrics, dict) else {}
    gate = report.get("gate", {})
    status = str(gate.get("status", "")) if isinstance(gate, dict) else ""
    precision = step.get("precision") if isinstance(step, dict) else None
    recall = step.get("recall") if isinstance(step, dict) else None
    problems: list[str] = []
    if status != "passed":
        problems.append(f"evaluation gate status is {status!r}")
    if not isinstance(precision, (int, float)) or precision < 0.90:
        problems.append(f"step precision {precision!r} below 0.90")
    if not isinstance(recall, (int, float)) or recall < 0.90:
        problems.append(f"step recall {recall!r} below 0.90")
    return _gate("step_detection", problems)


def evaluate_build_uncertainty_gate(data_dir: Path) -> QaGate:
    reports = sorted(
        (data_dir / "reports").glob("eval-*.json"),
        key=lambda path: path.name,
    )
    if not reports:
        return QaGate(
            "build_uncertainty",
            False,
            "no build-step QA evaluation report found",
        )
    try:
        report = json.loads(reports[-1].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return QaGate(
            "build_uncertainty", False, f"unreadable evaluation report: {exc}"
        )
    metrics = report.get("metrics", {})
    gate = report.get("gate", {})
    problems: list[str] = []
    if not isinstance(gate, dict) or gate.get("status") != "passed":
        problems.append("evaluation gate is not passed")
    if not isinstance(metrics, dict):
        problems.append("evaluation metrics are missing")
    else:
        unsupported = metrics.get("unsupported_populated_facts")
        if unsupported != 0:
            problems.append(
                f"unsupported populated facts {unsupported!r} must be 0"
            )
        provenance = metrics.get("fact_provenance")
        accuracy = (
            provenance.get("accuracy")
            if isinstance(provenance, dict)
            else None
        )
        if accuracy is not None and (
            not isinstance(accuracy, (int, float)) or accuracy < 1.0
        ):
            problems.append(
                f"build fact provenance accuracy {accuracy!r} below 1.0"
            )
    return _gate("build_uncertainty", problems)


def evaluate_build_provenance_gate(data_dir: Path) -> QaGate:
    paths = [
        data_dir / "ontology" / "book1-build-ontology.json",
        data_dir / "ontology" / "book2-build-ontology.json",
    ]
    existing = [path for path in paths if path.is_file()]
    if not existing:
        return QaGate(
            "build_provenance",
            True,
            "not applicable: no build ontology artifacts",
            applicable=False,
        )
    problems: list[str] = []
    checked = 0
    for path in existing:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"{path.name}: unreadable ({exc})")
            continue
        units = raw.get("units", []) if isinstance(raw, dict) else []
        for unit in units:
            if not isinstance(unit, dict):
                continue
            if unit.get("unit_type") != "build_step":
                continue
            checked += 1
            unit_id = str(unit.get("unit_id", ""))
            locator = unit.get("locator", {})
            if not isinstance(locator, dict):
                problems.append(f"{unit_id}: missing locator")
                continue
            if not isinstance(locator.get("page"), int):
                problems.append(f"{unit_id}: missing page locator")
            if locator.get("step") is None:
                problems.append(f"{unit_id}: missing step locator")
            if not str(locator.get("chunk_id", "")).strip():
                problems.append(f"{unit_id}: missing chunk_id locator")
            if not str(unit.get("source_id", "")).strip():
                problems.append(f"{unit_id}: missing source_id")
            if str(unit.get("review_state", "")) not in {
                "source_stated",
                "extracted",
                "reviewed",
                "needs_review",
                "unresolved",
                "unknown",
                "uncategorized",
            }:
                problems.append(f"{unit_id}: missing review_state")
    if checked == 0:
        problems.append("no build_step units found")
    return _gate("build_provenance", problems)


def evaluate_determinism_gate(
    data_dir: Path, fingerprint: str
) -> QaGate:
    reports = sorted(
        (data_dir / "reports").glob("ingest-qa-*.json"),
        key=lambda path: path.name,
    )
    prior: str | None = None
    for path in reports:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        value = raw.get("chunk_fingerprint")
        if isinstance(value, str):
            prior = value
    if prior is None:
        return QaGate(
            "determinism",
            True,
            "not applicable: no prior chunk fingerprint",
            applicable=False,
        )
    if prior != fingerprint:
        return QaGate(
            "determinism",
            False,
            f"chunk fingerprint changed: {prior} != {fingerprint}",
        )
    return QaGate("determinism", True, "chunk fingerprint matches prior run")


def run_qa(
    data_dir: Path,
    *,
    now: str | None = None,
    publish: bool = False,
) -> dict[str, Any]:
    """Write an ingestion QA report and optionally publish a clean run."""
    root = Path(data_dir)
    started = time.perf_counter()
    timestamp = now or datetime.now(UTC).isoformat(timespec="seconds")
    manifest_path = root / "manifest.json"
    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.is_file()
        else None
    )
    links_path = root / "raw" / "links" / "links.jsonl"
    records = (
        [
            json.loads(line)
            for line in links_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if links_path.is_file()
        else []
    )
    manifest_done = time.perf_counter()
    chunks = [
        json.loads(line)
        for path in sorted((root / "chunks").glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    link_chunks = [
        chunk
        for chunk in chunks
        if chunk.get("doc_type") == "link"
    ]
    link_result = evaluate_link_gates(
        records, link_chunks
    ) if records else LinkQaResult((), 0, 0)
    failed_links = [
        {
            "link_id": record.get("link_id"),
            "canonical_url": record.get("canonical_url"),
            "error": record.get("error"),
        }
        for record in records
        if record.get("status") == "failed"
    ]
    chunks_done = time.perf_counter()
    ocr_gate, flagged_pages = evaluate_ocr_gate(root)
    manifest_gate = evaluate_manifest_gate(manifest)
    chunk_gates, chunk_stats = evaluate_chunk_gates(manifest, chunks)
    gates = [
        manifest_gate,
        *chunk_gates,
        QaGate(
            "failed_links",
            not failed_links if records else True,
            "no link records" if not records else (
                "ok" if not failed_links else f"{len(failed_links)} failed link(s)"
            ),
        ),
        *link_result.gates,
        evaluate_link_fetch_gate(records),
        ocr_gate,
        evaluate_step_detection_gate(root),
        evaluate_build_provenance_gate(root),
        evaluate_build_uncertainty_gate(root),
        evaluate_determinism_gate(
            root, chunk_stats["chunk_fingerprint"]
        ),
    ]
    gates_done = time.perf_counter()
    published = publish_if_clean(root, gates, now=timestamp) if publish else None
    publish_done = time.perf_counter()
    payload = {
        "schema_version": "1",
        "generated_at": timestamp,
        "gates": [
            {
                "id": gate.id,
                "passed": gate.passed,
                "applicable": gate.applicable,
                "detail": gate.detail,
            }
            for gate in gates
        ],
        "manifest": (
            {
                "file_count": len(manifest.get("files", [])),
                "unique_count": sum(
                    1
                    for item in manifest.get("files", [])
                    if isinstance(item, dict) and not item.get("duplicate_of")
                ),
                "duplicate_group_count": len(
                    manifest.get("duplicate_groups", {})
                ),
                "unclassified_count": sum(
                    1
                    for item in manifest.get("files", [])
                    if isinstance(item, dict)
                    and item.get("kind") not in MANIFEST_KINDS
                ),
            }
            if isinstance(manifest, dict)
            else None
        ),
        "chunk_stats": chunk_stats,
        "chunk_fingerprint": chunk_stats["chunk_fingerprint"],
        "durations": {
            "total_seconds": round(publish_done - started, 6),
            "stages": {
                "manifest": round(manifest_done - started, 6),
                "chunks": round(chunks_done - manifest_done, 6),
                "gates": round(gates_done - chunks_done, 6),
                "publish": round(publish_done - gates_done, 6),
            },
        },
        "link_counts": {
            "records": len(records),
            "chunks": len(link_chunks),
        },
        "failed_links": failed_links,
        "flagged_pages": flagged_pages,
        "published": (
            {"published": published.published, "reason": published.reason}
            if published is not None
            else None
        ),
    }
    stamp = datetime.fromisoformat(timestamp).strftime("%Y-%m-%dT%H-%M-%S")
    path = root / "reports" / f"ingest-qa-{stamp}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return {**payload, "path": path}


def run_qa_cli(argv: Sequence[str] | None = None) -> int:
    """Run ingestion QA and optionally publish when every gate passes."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="T-012 ingestion QA gate.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parents[3] / "data",
    )
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args(argv)
    report = run_qa(args.data_dir, publish=args.publish)
    failed = [gate["id"] for gate in report["gates"] if not gate["passed"]]
    print(f"T-012 QA report: {report['path']}")
    print(
        f"links={report['link_counts']['records']} "
        f"failed_links={len(report['failed_links'])} "
        f"flagged_pages={len(report['flagged_pages'])}"
    )
    if failed:
        print(f"T-012 gates failed: {', '.join(sorted(failed))}", file=sys.stderr)
        return 1
    if args.publish:
        published = report.get("published") or {}
        print(f"T-012 publish: {published.get('reason', 'not requested')}")
    return 0


def publish_if_clean(
    data_dir: Path,
    gates: Sequence[QaGate],
    *,
    now: str | None = None,
) -> PublishResult:
    """Publish a deterministic manifest only when every gate passed."""
    failed = [gate.id for gate in gates if not gate.passed]
    if failed:
        return PublishResult(False, None, f"blocked by: {', '.join(sorted(failed))}")

    root = Path(data_dir)
    chunks_dir = root / "chunks"
    manifest_chunks: dict[str, dict[str, Any]] = {}
    chunk_records: list[dict[str, Any]] = []
    if chunks_dir.is_dir():
        for path in sorted(chunks_dir.glob("*.jsonl")):
            lines = [
                line
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            manifest_chunks[path.name] = {
                "count": len(lines),
                "sha256": _sha256(path),
            }
            chunk_records.extend(
                json.loads(line) for line in lines
            )
    payload = {
        "schema_version": "1",
        "published_at": now or datetime.now(UTC).isoformat(timespec="seconds"),
        "gates": {gate.id: gate.passed for gate in gates},
        "chunks": manifest_chunks,
        "chunk_fingerprint": chunk_fingerprint(chunk_records),
    }
    published_dir = root / "published"
    published_dir.mkdir(parents=True, exist_ok=True)
    destination = published_dir / "manifest.json"
    temporary = published_dir / "manifest.json.tmp"
    temporary.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, destination)
    return PublishResult(True, destination, "published")
