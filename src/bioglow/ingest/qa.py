"""Ingestion QA gates and atomic publish for link and chunk artifacts."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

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


def run_qa(
    data_dir: Path,
    *,
    now: str | None = None,
    publish: bool = False,
) -> dict[str, Any]:
    """Write an ingestion QA report and optionally publish a clean run."""
    root = Path(data_dir)
    timestamp = now or datetime.now(UTC).isoformat(timespec="seconds")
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
    chunks = [
        json.loads(line)
        for path in sorted((root / "chunks").glob("link-*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    link_result = evaluate_link_gates(records, chunks) if records else LinkQaResult(
        (), 0, 0
    )
    failed_links = [
        {
            "link_id": record.get("link_id"),
            "canonical_url": record.get("canonical_url"),
            "error": record.get("error"),
        }
        for record in records
        if record.get("status") == "failed"
    ]
    gates = [
        QaGate(
            "failed_links",
            not failed_links if records else True,
            "ok" if not failed_links else f"{len(failed_links)} failed link(s)",
        ),
        *link_result.gates,
    ]
    flagged_pages = []
    for page_path in sorted((root / "raw").glob("build-visual-*/page-*.json")):
        try:
            page = json.loads(page_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if page.get("low_confidence"):
            flagged_pages.append(
                {
                    "doc_id": page.get("doc_id"),
                    "page": page.get("page"),
                    "flags": page.get("flags", []),
                }
            )
    published = publish_if_clean(root, gates, now=timestamp) if publish else None
    payload = {
        "schema_version": "1",
        "generated_at": timestamp,
        "gates": [
            {"id": gate.id, "passed": gate.passed, "detail": gate.detail}
            for gate in gates
        ],
        "link_counts": {
            "records": len(records),
            "chunks": len(chunks),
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
    payload = {
        "schema_version": "1",
        "published_at": now or datetime.now(UTC).isoformat(timespec="seconds"),
        "gates": {gate.id: gate.passed for gate in gates},
        "chunks": manifest_chunks,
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
