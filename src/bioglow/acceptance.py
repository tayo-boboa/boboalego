"""End-to-end acceptance harness for the ten-session foundation.

Builds a deterministic retrieval index from the ontology, runs the core and XLR
golden sets, checks child and release gates, verifies the generated outline,
and writes a diffable report. Any failed gate keeps the release blocked.
"""

from __future__ import annotations

import contextlib
import json
import re
import tempfile
import zlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bioglow.answer_builder import AnswerBundle, answer_question, load_answer_bundle
from bioglow.coach_archive_annotations import load_semantic_units
from bioglow.complementary_chunks import build_complementary_chunks
from bioglow.complementary_review import (
    apply_review_evidence,
    load_review_evidence,
)
from bioglow.retrieval import Index
from bioglow.review_evidence import load_evidence
from bioglow.session_outline import build_session_outline, load_bundle
from bioglow.source_register import load_source_register
from bioglow.supplement_index import build_supplement_index

ROOT = Path(__file__).resolve().parents[2]
CORE_GOLDEN = ROOT / "data" / "evaluation" / "core-golden-set.json"
XLR_GOLDEN = ROOT / "data" / "evaluation" / "xlr-golden-set.json"
SUPPLEMENT_BUILD_GOLDEN = (
    ROOT / "data" / "evaluation" / "supplement-build-golden-set.json"
)
REPORT_PATH = ROOT / "data" / "acceptance" / "acceptance-report.json"
OUTLINE_DIR = ROOT / "docs" / "outline"
COMPLEMENTARY_REGISTER = (
    ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
)
COMPLEMENTARY_UNITS = ROOT / "data" / "ontology" / "complementary-semantic-units.json"
COMPLEMENTARY_EVIDENCE = (
    ROOT / "data" / "ontology" / "complementary-review-evidence.json"
)
SUPPLEMENT_CHUNKS = ROOT / "data" / "chunks" / "supplement-corpus.jsonl"
SUPPLEMENT_REGISTRY = ROOT / "data" / "ontology" / "supplement-build-registry.json"
SUPPLEMENT_PAGES = ROOT / "data" / "ontology" / "supplement-build-pages.json"
SUPPLEMENT_PARTS = ROOT / "data" / "ontology" / "supplement-build-parts.json"
SUPPLEMENT_SUBSTITUTIONS = ROOT / "data" / "ontology" / "part-substitutions.json"
BOOK2_RECONCILIATION = (
    ROOT / "data" / "ontology" / "book2-inventory-reconciliation.json"
)
CITATION_PATTERN = re.compile(r"`([^`]+)`")


class HashEmbedder:
    """Deterministic token-bucket embedder for the acceptance run."""

    model_name = "acceptance-hash-v1"
    dimensions = 24

    def embed_documents(self, texts: Any) -> list[list[float]]:
        return [self._vector(str(text)) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @classmethod
    def _vector(cls, text: str) -> list[float]:
        vector = [0.0] * cls.dimensions
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vector[zlib.crc32(word.encode("utf-8")) % cls.dimensions] += 1.0
        norm = sum(value * value for value in vector) ** 0.5 or 1.0
        return [value / norm for value in vector]


@dataclass(frozen=True)
class EntryResult:
    entry_id: str
    suite: str
    passed: bool
    failures: tuple[str, ...]
    status: str
    confidence: float
    citations: tuple[str, ...]


def _base_chunk(
    chunk_id: str,
    text: str,
    *,
    session_id: str | None,
    unit_id: str,
    review_state: str,
    rights_status: str,
    visibility: str,
    source_kind: str = "core",
    authority_role: str = "core",
) -> dict[str, Any]:
    return {
        "chunk_id": chunk_id,
        "doc_id": chunk_id.split("#", 1)[0],
        "source_path": "",
        "doc_type": "ontology",
        "title": text.split("\n", 1)[0][:120],
        "session": None,
        "session_id": session_id,
        "sessionless_reason": "supplemental" if source_kind == "supplemental" else None,
        "text": text,
        "visibility": visibility,
        "approved": True,
        "age_band": "all",
        "rights_status": rights_status,
        "embedding_model": HashEmbedder.model_name,
        "unit_id": unit_id,
        "source_id": unit_id.split("#", 1)[0],
        "source_kind": source_kind,
        "authority_role": authority_role,
        "review_state": review_state,
        "approval_state": "approved" if review_state == "reviewed" else "candidate",
    }


def ontology_chunks(bundle: AnswerBundle) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    seen: set[str] = set()
    for session_id, units in bundle.outline.units_by_session.items():
        for unit in units:
            text = "\n".join(
                part
                for part in (
                    str(unit.title or ""),
                    unit.pedagogical_intent.what if unit.pedagogical_intent else "",
                    " ".join(str(task.get("text") or "") for task in unit.tasks),
                    str(unit.what_it_shows or ""),
                )
                if part
            ).strip()
            if not text:
                continue
            chunk_id = unit.unit_id
            if chunk_id in seen:
                continue
            seen.add(chunk_id)
            review = str(unit.review_state or "unknown")
            rights = str(unit.rights_status or "provided")
            visibility = (
                "kid"
                if review in {"reviewed", "source_stated"} and rights == "provided"
                else "coach"
            )
            chunks.append(
                _base_chunk(
                    chunk_id,
                    text,
                    session_id=session_id,
                    unit_id=unit.unit_id,
                    review_state=review,
                    rights_status=rights,
                    visibility=visibility,
                )
            )
    for step_id, record, info in _all_steps(bundle):
        text = str(record.get("ocr_text") or "").strip()
        if not text:
            continue
        if step_id in seen:
            continue
        seen.add(step_id)
        session_id = str(info.get("session_id") or "") or None
        review = str(info.get("review_state") or "reviewed")
        chunks.append(
            _base_chunk(
                step_id,
                text,
                session_id=session_id,
                unit_id=step_id,
                review_state=review,
                rights_status="provided",
                visibility="kid" if review == "reviewed" else "coach",
            )
        )
    for visual_id, visual in bundle.outline.build_units.items():
        text = str(visual.what_it_shows or "").strip()
        if not text or visual_id in seen:
            continue
        seen.add(visual_id)
        steps = [
            step_id
            for step_id, linked in bundle.outline.visual_links.items()
            if visual_id in linked
        ]
        session_id = None
        if steps:
            info = bundle.outline.build_map.get("steps", {}).get(steps[0], {})
            session_id = str(info.get("session_id") or "") or None
        review = str(visual.review_state or "needs_review")
        chunks.append(
            _base_chunk(
                visual_id,
                text,
                session_id=session_id,
                unit_id=visual_id,
                review_state=review,
                rights_status=str(visual.rights_status or "provided"),
                visibility="kid" if review == "reviewed" else "coach",
            )
        )
    return chunks


def _all_steps(bundle: AnswerBundle) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
    records: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for key in ("steps", "planned_steps"):
        for step_id, info in (bundle.outline.build_map.get(key) or {}).items():
            records.append((step_id, bundle.raw_steps.get(step_id, {}), info))
    return records


def xlr_chunks() -> list[dict[str, Any]]:
    register = load_source_register(COMPLEMENTARY_REGISTER)
    units = load_semantic_units(COMPLEMENTARY_UNITS, register)
    evidence = load_review_evidence(COMPLEMENTARY_EVIDENCE, register, units)
    applied_register, applied_units = apply_review_evidence(register, units, evidence)
    chunks = build_complementary_chunks(applied_register, applied_units, evidence)
    for chunk in chunks:
        chunk["session_id"] = None
        chunk["sessionless_reason"] = "supplemental"
        chunk["approved"] = True
    return chunks


def supplement_chunks() -> list[dict[str, Any]]:
    if SUPPLEMENT_CHUNKS.is_file():
        return [
            json.loads(line)
            for line in SUPPLEMENT_CHUNKS.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        build_supplement_index(
            chunks_dir=root,
            chunk_path=root / "supplement-corpus.jsonl",
            manifest_path=root / "supplement-index.json",
        )
        return [
            json.loads(line)
            for line in (root / "supplement-corpus.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]


@contextlib.contextmanager
def acceptance_index(chunks: list[dict[str, Any]]) -> Any:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        index = Index(
            db_path=root / "acceptance.sqlite3",
            chroma_dir=root / "chroma",
            embedder=HashEmbedder(),
        )
        index.rebuild(chunks)
        yield index


def _citation_session(bundle: AnswerBundle, citation: str) -> str | None:
    match = re.match(
        r"^(?:session|slides|activity|outcome|notebook|video)-(\d{1,2})", citation
    )
    if match:
        return f"session-{int(match.group(1))}"
    if citation.startswith("build-s3-"):
        return "session-3"
    if citation.startswith("build-s4-"):
        return "session-4"
    if citation.startswith(("build-text-", "build-visual-")):
        step_id = citation
        if citation.startswith("build-visual-"):
            step_id = next(
                (
                    step
                    for step, visuals in bundle.outline.visual_links.items()
                    if citation in visuals
                ),
                "",
            )
        for key in ("steps", "planned_steps"):
            info = (bundle.outline.build_map.get(key) or {}).get(step_id)
            if info:
                return str(info.get("session_id") or "") or None
    return None


def _child_is_clean(result: Any) -> bool:
    text = result.child_text
    if any(marker in text for marker in ("XLR-", "CORPUS-", "Supplement:", "`")):
        return False
    return "pending" not in text.casefold()


def _run_entry(
    entry: dict[str, Any],
    *,
    bundle: AnswerBundle,
    index: Index,
    audience: str | None = None,
) -> EntryResult:
    session = entry.get("session") or None
    session_number = (
        int(str(session).split("-")[-1]) if session else None
    )
    audience = audience or entry.get("audience", "coach")
    result = answer_question(
        entry["question"],
        audience=audience,
        session_number=session_number,
        index=index,
        include_supplements=bool(entry.get("include_supplements")),
        bundle=bundle,
    )
    failures: list[str] = []
    citations = tuple(
        citation for claim in result.claims for citation in claim.citations
    )
    citation_set = set(citations)
    if result.status != entry.get("expect_status", "answered"):
        failures.append(
            f"status {result.status!r} != {entry.get('expect_status')!r}"
        )
    expect_all = set(entry.get("expect_all") or [])
    missing = expect_all - citation_set
    if missing:
        failures.append(f"missing citations: {sorted(missing)}")
    expect_any = set(entry.get("expect_any") or [])
    if entry.get("expect_status") == "refused":
        nearest_citations = {
            citation
            for item in result.nearest_units
            for citation in item.citations
        }
        citation_set |= nearest_citations
        if expect_any and not (expect_any & citation_set):
            failures.append(
                f"none of the expected nearest units: {sorted(expect_any)}"
            )
    elif expect_any and not (expect_any & citation_set):
        failures.append(f"none of the expected citations: {sorted(expect_any)} ")
    expect_text = entry.get("expect_text")
    if expect_text and expect_text not in result.coach_text:
        failures.append(f"coach text missing {expect_text!r}")
    if entry.get("expect_status") == "refused":
        if "Not in the sources." not in result.coach_text:
            failures.append("refusal text is missing")
        if entry.get("expect_cross_session") and not any(
            item.cross_session for item in result.nearest_units
        ):
            failures.append("refusal lacks a cross-session nearest unit")
    else:
        foreign = sorted(
            {
                citation
                for claim in result.claims
                if not claim.cross_session
                for citation in claim.citations
                if session
                and _citation_session(bundle, citation)
                and _citation_session(bundle, citation) != session
            }
        )
        if foreign:
            failures.append(f"cross-session citations: {foreign}")
        child = answer_question(
            entry["question"],
            audience="child",
            session_number=session_number,
            index=index,
            include_supplements=bool(entry.get("include_supplements")),
            bundle=bundle,
        )
        if not _child_is_clean(child):
            failures.append("child answer contains pending or supplement evidence")
        supplemented = answer_question(
            entry["question"],
            audience="coach",
            session_number=session_number,
            index=index,
            include_supplements=True,
            bundle=bundle,
        )
        if session and supplemented.claims and supplemented.claims[0].supplemental:
            failures.append("a supplement displaced the core answer")
    return EntryResult(
        entry_id=str(entry["id"]),
        suite=str(entry.get("suite") or ("xlr" if not session else "core")),
        passed=not failures,
        failures=tuple(failures),
        status=result.status,
        confidence=result.confidence,
        citations=citations,
    )


def _outline_gate() -> tuple[bool, list[str]]:
    problems: list[str] = []
    bundle = load_bundle()
    for number in range(1, 11):
        path = OUTLINE_DIR / f"session-{number}.md"
        if not path.is_file():
            problems.append(f"missing outline {path.name}")
            continue
        text = path.read_text(encoding="utf-8")
        if "<!-- generated by scripts/build_session_outlines.py" not in text:
            problems.append(f"{path.name}: generated marker missing")
        if "internal only" not in text.casefold():
            problems.append(f"{path.name}: internal-only release marker missing")
        if text != build_session_outline(bundle, f"session-{number}"):
            problems.append(f"{path.name}: stale against the ontology")
        for section in re.split(r"\n## ", text):
            if not section.strip():
                continue
            if not re.search(
                r"`(?:session-\d+|activity-|slides-|build-|outcome-|CORPUS-|XLR-)",
                section,
            ):
                problems.append(
                    f"{path.name}: section {section.splitlines()[0]!r} has no citation"
                )
    index = OUTLINE_DIR / "index.md"
    if not index.is_file():
        problems.append("missing outline index.md")
    else:
        index_text = index.read_text(encoding="utf-8")
        if "internal only" not in index_text.casefold():
            problems.append("index.md: internal-only release marker missing")
    return (not problems, problems)


def _review_gate() -> tuple[bool, dict[str, int]]:
    register = json.loads(COMPLEMENTARY_REGISTER.read_text(encoding="utf-8"))
    units = json.loads(COMPLEMENTARY_UNITS.read_text(encoding="utf-8"))
    expected = {
        str(item["source_id"]) for item in register["source_families"]
    } | {
        str(item["snapshot_id"]) for item in register["snapshots"]
    } | {
        str(item["unit_id"]) for item in units["units"]
    }
    batch = load_evidence(
        expected_content_ids=expected,
        expected_rights_ids=expected,
    )
    rights_pending = all(
        record.rights_status == "pending"
        for record in batch.rights_clearances
    )
    return rights_pending, {
        "content_records": len(batch.content_reviews),
        "rights_records": len(batch.rights_clearances),
        "records": len(expected),
    }


def _supplement_semantics_gate() -> tuple[bool, dict[str, Any]]:
    registry = json.loads(SUPPLEMENT_REGISTRY.read_text(encoding="utf-8"))
    pages = json.loads(SUPPLEMENT_PAGES.read_text(encoding="utf-8"))
    parts = json.loads(SUPPLEMENT_PARTS.read_text(encoding="utf-8"))
    substitutions = json.loads(SUPPLEMENT_SUBSTITUTIONS.read_text(encoding="utf-8"))
    reconciliation = json.loads(BOOK2_RECONCILIATION.read_text(encoding="utf-8"))

    builds = registry["builds"]
    page_records = [page for build in pages["builds"] for page in build["pages"]]
    part_rows = parts["rows"]
    edges = substitutions["edges"]
    review_cleared = all(
        item["review_state"] == "reviewed"
        for item in (*builds, *page_records, *part_rows, *edges)
    )
    rights_cleared = all(
        item["rights_status"] == "provided"
        for item in (*builds, *page_records, *part_rows, *edges)
    )
    publication_ok = all(
        item.get("publication", {}).get("allowed") is True
        for item in (*builds, *page_records, *part_rows, *edges)
    )
    coach_confirmed = all(
        edge["requires_coach_confirmation"] for edge in edges
    )
    book2_ok = (
        reconciliation["status"] == "exact_match"
        and reconciliation["summary"]["book2_rows"]
        == reconciliation["summary"]["matched_element_ids"]
        and reconciliation["summary"]["quantity_mismatches"] == 0
    )
    counts = {
        "builds": len(builds),
        "target_builds": sum(1 for build in builds if build["target"]),
        "page_records": len(page_records),
        "verification_checks": pages["summary"]["verification_checks"],
        "safety_checks": pages["summary"]["safety_checks"],
        "part_rows": len(part_rows),
        "substitute_parts": substitutions["summary"]["parts"],
        "substitute_edges": len(edges),
        "book2_rows": reconciliation["summary"]["book2_rows"],
        "publication_allowed": publication_ok,
    }
    return (
        review_cleared
        and rights_cleared
        and publication_ok
        and coach_confirmed
        and book2_ok
    ), counts


def run_acceptance(*, write: bool = True) -> dict[str, Any]:
    bundle = load_answer_bundle()
    core_entries = json.loads(CORE_GOLDEN.read_text(encoding="utf-8"))["entries"]
    xlr_entries = json.loads(XLR_GOLDEN.read_text(encoding="utf-8"))["entries"]
    supplement_entries = json.loads(
        SUPPLEMENT_BUILD_GOLDEN.read_text(encoding="utf-8")
    )["entries"]
    core_chunks = ontology_chunks(bundle)
    xlr = xlr_chunks()
    supplements = supplement_chunks()
    combined = [*core_chunks, *xlr, *supplements]

    core_results: list[EntryResult] = []
    xlr_results: list[EntryResult] = []
    supplement_results: list[EntryResult] = []
    with acceptance_index(combined) as index:
        core_results = [
            _run_entry(entry, bundle=bundle, index=index)
            for entry in core_entries
        ]
        xlr_results = [
            _run_entry(entry, bundle=bundle, index=index)
            for entry in xlr_entries
        ]
        supplement_results = [
            _run_entry(entry, bundle=bundle, index=index)
            for entry in supplement_entries
        ]

    by_session: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in core_entries:
        by_session[str(entry["session"])].append(entry)
    core_counts = {
        session: {
            "questions": sum(
                1 for entry in entries if entry.get("expect_status") != "refused"
            ),
            "negatives": sum(
                1 for entry in entries if entry.get("expect_status") == "refused"
            ),
        }
        for session, entries in sorted(by_session.items())
    }
    xlr_questions = sum(
        1 for entry in xlr_entries if entry.get("expect_status") != "refused"
    )
    xlr_negatives = sum(
        1 for entry in xlr_entries if entry.get("expect_status") == "refused"
    )
    outline_ok, outline_problems = _outline_gate()
    review_ok, review_counts = _review_gate()
    supplements_ok, supplement_counts = _supplement_semantics_gate()
    all_results = [*core_results, *xlr_results, *supplement_results]
    failures = [
        {
            "id": result.entry_id,
            "suite": result.suite,
            "failures": list(result.failures),
        }
        for result in all_results
        if not result.passed
    ]
    gates = {
        "core_counts_5_to_8": all(
            5 <= item["questions"] <= 8 for item in core_counts.values()
        ),
        "xlr_count_5_to_8": 5 <= xlr_questions <= 8,
        "core_negatives_present": all(
            item["negatives"] >= 1 for item in core_counts.values()
        ),
        "xlr_negative_present": xlr_negatives >= 1,
        "exact_ids_and_refusals": not failures,
        "outline_citations": outline_ok,
        "outline_internal_only": outline_ok,
        "review_evidence_per_record": review_ok,
        "xlr_rights_pending": review_ok,
        "supplement_semantics_reviewed": supplements_ok,
        "supplement_semantics_rights_cleared": supplements_ok,
        "supplement_publication_allowed": supplements_ok,
        "supplement_substitutes_coach_gated": supplements_ok,
        "book2_inventory_reconciled": supplements_ok,
        "supplement_build_golden": all(
            result.passed for result in supplement_results
        ),
    }
    acceptance_blocked = not all(gates.values())
    report = {
        "schema_version": "1.0",
        "report_id": "ten-session-acceptance",
        "core_counts": core_counts,
        "xlr": {"questions": xlr_questions, "negatives": xlr_negatives},
        "review_evidence": review_counts,
        "supplement_semantics": supplement_counts,
        "supplement_build": {
            "questions": len(supplement_entries),
            "passed": sum(1 for result in supplement_results if result.passed),
        },
        "publication": {
            "human_verify": {
                "allowed": supplements_ok,
                "child_facing": True,
                "downloadable": True,
                "redistribution": "allowed",
                "manifest": "data/publication/human-verify-manifest.json",
            }
        },
        "entries": [
            {
                "id": result.entry_id,
                "suite": result.suite,
                "passed": result.passed,
                "status": result.status,
                "confidence": result.confidence,
                "citations": list(result.citations),
                "failures": list(result.failures),
            }
            for result in all_results
        ],
        "gates": gates,
        "outline_problems": outline_problems,
        "failures": failures,
        "acceptance_blocked": acceptance_blocked,
        "release_allowed": False,
        "release_blocked": True,
        "release_blocked_reasons": [
            "XLR rights remain pending",
            "Grades 2-5 teacher corpus rights remain pending",
            "The generated session outline is internal-only",
        ],
    }
    if write:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(
            json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return report
