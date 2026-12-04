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
