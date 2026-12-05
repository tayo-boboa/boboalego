from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.qa import (  # noqa: E402
    evaluate_link_gates,
    publish_if_clean,
    run_qa,
)


def link_record(**overrides: object) -> dict:
    record = {
        "link_id": "link-001",
        "source_url": "https://example.com/rainforest?utm_source=x",
        "canonical_url": "https://example.com/rainforest",
        "domain_class": "other",
        "page": 2,
        "bbox": [10.0, 10.0, 50.0, 30.0],
        "section": "Session 1: Canopy Connections",
        "anchor_text": "Rainforest habitat resources",
        "title": "Rainforest habitats",
        "content_sha256": "content-hash",
        "resource_type": "web_page",
        "session_ids": [1],
        "topic_ids": ["rainforest", "habitats"],
        "taxonomy_state": "classified",
        "taxonomy_evidence": {
            "source": "index_heading_and_page_title",
            "text": "Session 1: Canopy Connections; Rainforest habitats",
        },
        "rights_status": "article_snapshot",
        "status": "approved",
        "skip_reason": None,
        "http_status": 200,
        "retrieval_date": "2026-12-04T10:00:00+00:00",
        "html_path": "snapshots/link-001.html",
        "text_path": "snapshots/link-001.txt",
        "error": None,
        "approved": True,
        "review_state": "approved",
        "chunk_id": "link-001#c01",
        "approved_by": "coach",
        "approved_at": "2026-12-04T10:05:00+00:00",
    }
    record.update(overrides)
    return record


def link_chunk(**overrides: object) -> dict:
    chunk = {
        "chunk_id": "link-001#c01",
        "doc_id": "link-001",
        "source_path": "snapshots/link-001.txt",
        "source_url": "https://example.com/rainforest",
        "doc_type": "link",
        "title": "Session 1: Canopy Connections",
        "session": None,
        "page": 2,
        "slide": None,
        "step": None,
        "bbox": [10.0, 10.0, 50.0, 30.0],
        "crop_path": None,
        "text": "Rainforest facts",
        "rights_status": "article_snapshot",
        "approved": True,
        "review_state": "approved",
        "visibility": "coach",
        "link_schema_version": "1",
        "link_status": "approved",
        "link_domain_class": "other",
        "link_retrieval_date": "2026-12-04T10:00:00+00:00",
        "link_section": "Session 1: Canopy Connections",
        "link_anchor_text": "Rainforest habitat resources",
        "link_content_sha256": "content-hash",
        "link_resource_type": "web_page",
        "link_session_ids": [1],
        "link_topic_ids": ["rainforest", "habitats"],
        "link_taxonomy_state": "classified",
        "link_title": "Rainforest habitats",
        "link_rights_status": "article_snapshot",
        "link_taxonomy_evidence": {
            "source": "index_heading_and_page_title",
            "text": "Session 1: Canopy Connections; Rainforest habitats",
        },
        "link_skip_reason": None,
    }
    chunk.update(overrides)
    return chunk


class LinkGateTests(unittest.TestCase):
    def test_valid_link_record_and_chunk_pass_schema_and_taxonomy(self) -> None:
        result = evaluate_link_gates([link_record()], [link_chunk()])

        self.assertTrue(all(gate.passed for gate in result.gates))
        self.assertEqual(result.link_count, 1)
        self.assertEqual(result.chunk_count, 1)

    def test_missing_link_taxonomy_field_fails_the_schema_gate(self) -> None:
        chunk = link_chunk()
        del chunk["link_domain_class"]

        result = evaluate_link_gates([link_record()], [chunk])

        failed = {gate.id for gate in result.gates if not gate.passed}
        self.assertIn("link_schema", failed)

    def test_invalid_domain_taxonomy_fails_the_taxonomy_gate(self) -> None:
        result = evaluate_link_gates(
            [link_record(domain_class="unclassified")],
            [link_chunk(link_domain_class="unclassified")],
        )

        failed = {gate.id for gate in result.gates if not gate.passed}
        self.assertIn("link_taxonomy", failed)

    def test_uncontrolled_content_topic_fails_the_taxonomy_gate(self) -> None:
        result = evaluate_link_gates(
            [link_record(topic_ids=["moon_base"])],
            [link_chunk(link_topic_ids=["moon_base"])],
        )

        failed = {gate.id for gate in result.gates if not gate.passed}
        self.assertIn("link_taxonomy", failed)

    def test_missing_content_topic_taxonomy_fails_link_schema_gate(self) -> None:
        chunk = link_chunk()
        del chunk["link_topic_ids"]

        result = evaluate_link_gates([link_record()], [chunk])

        failed = {gate.id for gate in result.gates if not gate.passed}
        self.assertIn("link_schema", failed)

    def test_link_chunk_must_stay_coach_only_and_match_approval(self) -> None:
        result = evaluate_link_gates(
            [link_record(approved=False, status="pending", review_state="pending")],
            [
                link_chunk(
                    approved=False,
                    review_state="pending",
                    link_status="pending",
                    visibility="kid",
                )
            ],
        )

        failed = {gate.id for gate in result.gates if not gate.passed}
        self.assertIn("link_approval", failed)


class RunQaTests(unittest.TestCase):
    def test_report_includes_link_taxonomy_and_failed_link_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            links_dir = data_dir / "raw" / "links"
            links_dir.mkdir(parents=True)
            failed = link_record(
                link_id="link-002",
                canonical_url="https://broken.example/page",
                source_url="https://broken.example/page",
                status="failed",
                approved=False,
                review_state="pending",
                chunk_id=None,
                error="HTTP 403",
            )
            (links_dir / "links.jsonl").write_text(
                json.dumps(failed) + "\n", encoding="utf-8"
            )

            report = run_qa(data_dir, now="2026-12-04T12:00:00+00:00")

            self.assertEqual(
                report["path"],
                data_dir / "reports" / "ingest-qa-2026-12-04T12-00-00.json",
            )
            payload = json.loads(report["path"].read_text(encoding="utf-8"))
            gates = {gate["id"]: gate["passed"] for gate in payload["gates"]}
            self.assertTrue(gates["link_schema"])
            self.assertTrue(gates["link_taxonomy"])
            self.assertFalse(gates["failed_links"])
            self.assertEqual(payload["failed_links"][0]["link_id"], "link-002")
            self.assertEqual(payload["link_counts"]["records"], 1)


class PublishGateTests(unittest.TestCase):
    def test_failed_gate_blocks_publish(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            gates = evaluate_link_gates(
                [link_record(domain_class="unclassified")],
                [link_chunk(link_domain_class="unclassified")],
            ).gates

            result = publish_if_clean(data_dir, gates)

            self.assertFalse(result.published)
            self.assertIsNone(result.path)
            self.assertIn("link_taxonomy", result.reason)

    def test_clean_gate_publishes_manifest_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            chunks_dir = data_dir / "chunks"
            chunks_dir.mkdir()
            (chunks_dir / "link-001.jsonl").write_text(
                json.dumps(link_chunk()) + "\n", encoding="utf-8"
            )
            gates = evaluate_link_gates([link_record()], [link_chunk()]).gates

            result = publish_if_clean(
                data_dir,
                gates,
                now="2026-12-04T11:00:00+00:00",
            )

            self.assertTrue(result.published)
            self.assertIsNotNone(result.path)
            payload = json.loads(result.path.read_text(encoding="utf-8"))
            self.assertEqual(payload["published_at"], "2026-12-04T11:00:00+00:00")
            self.assertEqual(payload["chunks"]["link-001.jsonl"]["count"], 1)
            self.assertEqual(
                sorted(path.name for path in (data_dir / "published").glob("*.tmp")),
                [],
            )


def manifest_entry(index: int) -> dict:
    return {
        "path": f"doc-{index:03d}.pdf",
        "size": 100 + index,
        "sha256": f"{index:064x}",
        "kind": "pdf",
        "duplicate_of": None,
    }


def chunk_entry(index: int) -> dict:
    return {
        "chunk_id": f"doc-{index:03d}#p001#c01",
        "doc_id": f"doc-{index:03d}",
        "source_path": f"doc-{index:03d}.pdf",
        "doc_type": "pdf",
        "title": f"Document {index}",
        "text": f"Unique source text for document {index}.",
        "page": 1,
        "slide": None,
        "step": None,
        "row": None,
        "source_url": None,
        "visibility": "kid",
        "approved": True,
        "rights_status": "provided",
        "age_band": "all",
        "chunker_version": "1",
        "embedding_model": "bge-small-en-v1.5",
    }


def write_ingest_fixture(
    data_dir: Path,
    *,
    unique: int = 32,
    include_duplicate: bool = True,
    omit_chunk_for: int | None = None,
    chunk_mutator=None,
    extra_chunks: tuple[dict, ...] = (),
    manifest_mutator=None,
) -> None:
    files = [manifest_entry(index) for index in range(unique)]
    if include_duplicate:
        duplicate = manifest_entry(unique)
        duplicate["path"] = "duplicate.pdf"
        duplicate["duplicate_of"] = "doc-000.pdf"
        files.append(duplicate)
    manifest = {
        "schema_version": "1",
        "generated_at": "2026-12-04T00:00:00+00:00",
        "root_label": "test",
        "files": files,
        "duplicate_groups": (
            {"doc-000.pdf": ["duplicate.pdf"]} if include_duplicate else {}
        ),
        "stats": {
            "file_count": len(files),
            "total_bytes": sum(entry["size"] for entry in files),
            "by_kind": {},
            "duplicate_group_count": 1 if include_duplicate else 0,
            "duplicate_file_count": 1 if include_duplicate else 0,
        },
    }
    if manifest_mutator is not None:
        manifest_mutator(manifest)
    (data_dir / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    chunks_dir = data_dir / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    for index in range(unique):
        if index == omit_chunk_for:
            continue
        chunk = chunk_entry(index)
        if chunk_mutator is not None:
            chunk_mutator(index, chunk)
        (chunks_dir / f"doc-{index:03d}.jsonl").write_text(
            json.dumps(chunk) + "\n", encoding="utf-8"
        )
    if extra_chunks:
        target = chunks_dir / "doc-000.jsonl"
        existing = target.read_text(encoding="utf-8") if target.is_file() else ""
        target.write_text(
            existing + "".join(json.dumps(chunk) + "\n" for chunk in extra_chunks),
            encoding="utf-8",
        )


class IngestGateTests(unittest.TestCase):
    def run_fixture(self, data_dir: Path) -> dict:
        return run_qa(data_dir, now="2026-12-04T12:30:00+00:00")

    def gate_map(self, report: dict) -> dict[str, bool]:
        return {gate["id"]: gate["passed"] for gate in report["gates"]}

    def test_clean_manifest_and_chunks_pass_all_core_gates(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir)
            gates = self.gate_map(self.run_fixture(data_dir))

        for gate_id in (
            "manifest_reconciliation",
            "chunk_coverage",
            "citation_completeness",
            "empty_chunks",
            "duplicate_chunks",
            "approval_state",
        ):
            self.assertTrue(gates[gate_id], gate_id)

    def test_missing_document_chunk_fails_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir, omit_chunk_for=3)
            report = self.run_fixture(data_dir)
            gates = self.gate_map(report)

        self.assertFalse(gates["chunk_coverage"])
        self.assertIn("doc-003.pdf", json.dumps(report, default=str))

    def test_empty_citationless_and_unapproved_chunks_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(
                data_dir,
                chunk_mutator=lambda index, chunk: (
                    chunk.update({"text": ""}) if index == 2 else None,
                    chunk.update({"page": None}) if index == 3 else None,
                    chunk.update({"approved": False}) if index == 4 else None,
                ),
            )
            gates = self.gate_map(self.run_fixture(data_dir))

        self.assertFalse(gates["empty_chunks"])
        self.assertFalse(gates["citation_completeness"])
        self.assertFalse(gates["approval_state"])

    def test_duplicate_text_above_threshold_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            duplicate = chunk_entry(10)
            duplicate["chunk_id"] = "doc-010#p001#c02"
            write_ingest_fixture(data_dir, extra_chunks=(duplicate,))
            gates = self.gate_map(self.run_fixture(data_dir))

        self.assertFalse(gates["duplicate_chunks"])

    def test_manifest_count_and_unclassified_drift_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)

            def mutate(manifest: dict) -> None:
                manifest["stats"]["duplicate_group_count"] = 0
                manifest["files"][0]["kind"] = ""

            write_ingest_fixture(data_dir, manifest_mutator=mutate)
            gates = self.gate_map(self.run_fixture(data_dir))

        self.assertFalse(gates["manifest_reconciliation"])


class ChunkCountGateTests(unittest.TestCase):
    def test_chunk_count_gate_requires_corpus_band(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            extra = []
            for index in range(1000 - 32):
                chunk = chunk_entry(0)
                chunk["chunk_id"] = f"doc-000#extra{index:04d}"
                chunk["text"] = f"Unique extra source text {index}."
                extra.append(chunk)
            write_ingest_fixture(data_dir, extra_chunks=tuple(extra))
            report = run_qa(data_dir, now="2026-12-04T12:40:00+00:00")
            gates = {gate["id"]: gate["passed"] for gate in report["gates"]}

        self.assertTrue(gates["chunk_count"])


def write_ocr_page(
    data_dir: Path,
    *,
    doc_id: str = "build-visual-1",
    page: int = 1,
    confidence: float = 0.9,
    low: bool = False,
) -> None:
    path = data_dir / "raw" / doc_id / f"page-{page}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "doc_id": doc_id,
                "page": page,
                "mean_confidence": confidence,
                "low_confidence": low,
                "flags": ["low_confidence"] if low else [],
                "blocks": [],
                "text": "",
            }
        ),
        encoding="utf-8",
    )


def write_eval_report(
    data_dir: Path,
    *,
    status: str = "passed",
    precision: float = 0.95,
    recall: float = 0.95,
    name: str = "eval-2026-12-04T12-00-00.json",
    unsupported: int = 0,
    provenance_accuracy: float = 1.0,
) -> None:
    path = data_dir / "reports" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "sample_id": "sample",
                "gate": {"status": status, "reasons": []},
                "metrics": {
                    "step_detection": {
                        "precision": precision,
                        "recall": recall,
                    },
                    "unsupported_populated_facts": unsupported,
                    "fact_provenance": {
                        "accuracy": provenance_accuracy,
                    },
                },
            }
        ),
        encoding="utf-8",
    )


def write_prior_report(
    data_dir: Path,
    fingerprint: str,
    name: str = "ingest-qa-2026-12-04T11-00-00.json",
) -> None:
    path = data_dir / "reports" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"chunk_fingerprint": fingerprint}),
        encoding="utf-8",
    )


def write_build_ontology(
    data_dir: Path,
    *,
    valid: bool = True,
    name: str = "book1-build-ontology.json",
) -> None:
    unit = {
        "unit_id": "build-text-1#p002-step01",
        "unit_type": "build_step",
        "source_id": "build-text-1",
        "parent_id": None,
        "locator": {"page": 2, "step": 1, "chunk_id": "build-text-1#p002-step01"},
        "pedagogical_intent": None,
        "assistant_intents": [],
        "facilitation_moves": [],
        "timing": {},
        "review_state": "source_stated",
        "visual_role": None,
        "visual_message": None,
        "bounds": None,
    }
    if not valid:
        unit["locator"] = {"chunk_id": "build-text-1#p002-step01"}
        unit["review_state"] = None
    path = data_dir / "ontology" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.3",
                "program_purpose": "test",
                "sources": [],
                "sessions": [],
                "outcomes": [],
                "units": [unit],
                "governance": [],
                "coverage": [],
            }
        ),
        encoding="utf-8",
    )


class IngestExtendedGateTests(unittest.TestCase):
    def gate(self, report: dict, gate_id: str) -> dict:
        return next(gate for gate in report["gates"] if gate["id"] == gate_id)

    def test_ocr_confidence_gate_passes_and_flags_low_pages(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir)
            write_ocr_page(data_dir, confidence=0.92, low=False)
            report = run_qa(data_dir, now="2026-12-04T13:00:00+00:00")
            self.assertTrue(self.gate(report, "ocr_confidence")["passed"])

            write_ocr_page(data_dir, confidence=0.42, low=True)
            report = run_qa(data_dir, now="2026-12-04T13:01:00+00:00")
            gate = self.gate(report, "ocr_confidence")
            self.assertFalse(gate["passed"])
            self.assertTrue(report["flagged_pages"])

    def test_link_fetch_requires_a_recorded_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            links_dir = data_dir / "raw" / "links"
            links_dir.mkdir(parents=True)
            record = link_record()
            (links_dir / "links.jsonl").write_text(
                json.dumps(record) + "\n", encoding="utf-8"
            )
            report = run_qa(data_dir, now="2026-12-04T13:02:00+00:00")
            self.assertTrue(self.gate(report, "link_fetch")["passed"])

            record.pop("status")
            (links_dir / "links.jsonl").write_text(
                json.dumps(record) + "\n", encoding="utf-8"
            )
            report = run_qa(data_dir, now="2026-12-04T13:03:00+00:00")
            self.assertFalse(self.gate(report, "link_fetch")["passed"])

    def test_step_detection_requires_passing_evaluation_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir)
            write_eval_report(data_dir, status="passed", precision=0.95, recall=0.95)
            report = run_qa(data_dir, now="2026-12-04T13:04:00+00:00")
            self.assertTrue(self.gate(report, "step_detection")["passed"])

            write_eval_report(data_dir, status="failed", precision=0.50, recall=0.50)
            report = run_qa(data_dir, now="2026-12-04T13:05:00+00:00")
            self.assertFalse(self.gate(report, "step_detection")["passed"])

    def test_build_uncertainty_gate_requires_zero_unsupported_facts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir)
            write_eval_report(data_dir, unsupported=0)
            report = run_qa(data_dir, now="2026-12-04T13:05:30+00:00")
            self.assertTrue(self.gate(report, "build_uncertainty")["passed"])

            write_eval_report(data_dir, unsupported=1)
            report = run_qa(data_dir, now="2026-12-04T13:05:45+00:00")
            self.assertFalse(self.gate(report, "build_uncertainty")["passed"])

    def test_build_provenance_gate_checks_build_step_locators(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir)
            write_build_ontology(data_dir, valid=True)
            report = run_qa(data_dir, now="2026-12-04T13:06:00+00:00")
            self.assertTrue(self.gate(report, "build_provenance")["passed"])

            write_build_ontology(data_dir, valid=False)
            report = run_qa(data_dir, now="2026-12-04T13:07:00+00:00")
            self.assertFalse(self.gate(report, "build_provenance")["passed"])

    def test_determinism_gate_compares_prior_chunk_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir)
            first = run_qa(data_dir, now="2026-12-04T13:08:00+00:00")
            fingerprint = first["chunk_stats"]["chunk_fingerprint"]
            write_prior_report(data_dir, fingerprint)
            report = run_qa(data_dir, now="2026-12-04T13:09:00+00:00")
            self.assertTrue(self.gate(report, "determinism")["passed"])

            write_prior_report(
                data_dir,
                "different-fingerprint",
                name="ingest-qa-2026-12-04T13-09-30.json",
            )
            report = run_qa(data_dir, now="2026-12-04T13:10:00+00:00")
            self.assertFalse(self.gate(report, "determinism")["passed"])

    def test_report_includes_durations(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            write_ingest_fixture(data_dir)
            report = run_qa(data_dir, now="2026-12-04T13:11:00+00:00")

        self.assertIn("durations", report)
        self.assertGreaterEqual(report["durations"]["total_seconds"], 0)
        self.assertIn("manifest", report["durations"]["stages"])
        self.assertIn("chunks", report["durations"]["stages"])
        self.assertIn("gates", report["durations"]["stages"])


class PublishFingerprintTests(unittest.TestCase):
    def test_publish_manifest_includes_chunk_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            chunks_dir = data_dir / "chunks"
            chunks_dir.mkdir()
            chunk = chunk_entry(0)
            (chunks_dir / "doc-000.jsonl").write_text(
                json.dumps(chunk) + "\n", encoding="utf-8"
            )
            from bioglow.ingest.qa import (
                QaGate,
                chunk_fingerprint,
                publish_if_clean,
            )

            result = publish_if_clean(
                data_dir,
                [QaGate("test", True, "ok")],
                now="2026-12-04T14:00:00+00:00",
            )
            self.assertTrue(result.published)
            payload = json.loads(result.path.read_text(encoding="utf-8"))
            self.assertEqual(
                payload["chunk_fingerprint"],
                chunk_fingerprint([chunk]),
            )
