from __future__ import annotations

import json
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.config import Settings  # noqa: E402
from bioglow.ingest.pipeline import Pipeline, run_cli  # noqa: E402

DIMENSIONS = 16


class FakeEmbedder:
    model_name = "fake-embedder"

    def __init__(self) -> None:
        self.document_calls = 0

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        import math
        import re
        import zlib

        self.document_calls += 1
        vectors: list[list[float]] = []
        for text in texts:
            vector = [0.0] * DIMENSIONS
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                vector[zlib.crc32(word.encode("utf-8")) % DIMENSIONS] += 1.0
            norm = math.sqrt(sum(value * value for value in vector)) or 1.0
            vectors.append([value / norm for value in vector])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class Clock:
    def __init__(self) -> None:
        self.current = datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self.current += timedelta(seconds=1)
        return self.current


def settings_for(root: Path) -> Settings:
    data = root / "data"
    source = root / "source"
    data.mkdir(parents=True, exist_ok=True)
    source.mkdir(parents=True, exist_ok=True)
    return replace(
        Settings.from_env(),
        root=root,
        source_dir=source,
        data_dir=data,
        chroma_dir=data / "chroma",
        media_dir=data / "media",
        db_path=data / "bioglow.sqlite3",
    )


def block(text: str, *, heading: bool = False) -> dict[str, Any]:
    return {
        "record_id": "session-guide#p001#b00",
        "doc_id": "session-guide",
        "source_path": "Session Material/bioglow-Team-Session-Guide.pdf",
        "page": 1,
        "page_width": 600.0,
        "page_height": 800.0,
        "bbox": [50.0, 50.0, 550.0, 120.0],
        "text": text,
        "is_heading": heading,
        "is_table": False,
        "table_index": None,
        "font_size": 22.0 if heading else 11.0,
        "bold": heading,
    }


def write_corpus(data_dir: Path) -> None:
    raw = data_dir / "raw"
    (raw / "session-guide").mkdir(parents=True)
    (raw / "session-guide" / "pages.json").write_text(
        json.dumps(
            {
                "doc_id": "session-guide",
                "source_path": "Session Material/bioglow-Team-Session-Guide.pdf",
                "page_count": 1,
                "pages": [
                    {
                        "page": 1,
                        "width": 600.0,
                        "height": 800.0,
                        "blocks": [
                            block("Session 1: Canopy Connections", heading=True),
                            block(
                                "The children explore the rainforest canopy and name the animals. "
                                * 6
                            ),
                        ],
                        "tables": [],
                        "removed_repeated": [],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (raw / "slides-4").mkdir(parents=True)
    (raw / "slides-4" / "slides.json").write_text(
        json.dumps(
            {
                "doc_id": "slides-4",
                "source_path": (
                    "Team-Curricullum/Session-Slides/"
                    "fll-explore-bioglow-session-slides-4.pptx"
                ),
                "slide_count": 1,
                "slides": [
                    {
                        "slide": 1,
                        "title": "SESSION 4 | Treehouse Camp",
                        "bullets": ["I can design a treehouse."],
                        "notes": "Say hello.",
                        "text": "SESSION 4 | Treehouse Camp\nI can design a treehouse.\nSay hello.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (raw / "workbook").mkdir(parents=True)
    (raw / "workbook" / "sheets.json").write_text(
        json.dumps(
            {
                "doc_id": "workbook",
                "source_path": "First-Inspire Workbook.xlsx",
                "sheet_count": 1,
                "sheets": [
                    {
                        "sheet": "Onboarding",
                        "header": ["section", "item 1"],
                        "rows": [
                            {
                                "row": 1,
                                "values": ["Setup account", "access to team site"],
                                "header": ["section", "item 1"],
                                "text": "section: Setup account | item 1: access to team site",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (data_dir / "manifest.json").write_text(
        json.dumps(
            {
                "files": [
                    {
                        "path": "Session Material/bioglow-Team-Session-Guide.pdf",
                        "sha256": "pdf-hash",
                        "kind": "pdf",
                    },
                    {
                        "path": (
                            "Team-Curricullum/Session-Slides/"
                            "fll-explore-bioglow-session-slides-4.pptx"
                        ),
                        "sha256": "pptx-hash",
                        "kind": "pptx",
                    },
                    {
                        "path": "First-Inspire Workbook.xlsx",
                        "sha256": "xlsx-hash",
                        "kind": "xlsx",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )


def write_pdf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72.0, 72.0), text)
    document.save(path)
    document.close()


class PipelineRunTests(unittest.TestCase):
    def test_chunk_embed_index_and_qa_run_from_one_call(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            settings = settings_for(root)
            write_corpus(settings.data_dir)
            embedder = FakeEmbedder()

            report = Pipeline(settings, embedder, now=Clock()).run(
                stages=("chunk", "embed", "index", "qa")
            )

            self.assertIsNotNone(report.path)
            assert report.path is not None
            payload = json.loads(report.path.read_text(encoding="utf-8"))

            self.assertEqual(report.status, "ok")
            self.assertEqual(report.counts["documents"], 3)
            self.assertEqual(report.counts["chunks"], 3)
            self.assertEqual(report.counts["vectors"], 3)
            self.assertEqual(report.counts["fts_rows"], 3)
            self.assertEqual(report.counts["duplicate_vectors"], 0)
            self.assertEqual(embedder.document_calls, 1)
            self.assertEqual(
                {stage.name: stage.status for stage in report.stages},
                {"chunk": "ok", "embed": "ok", "index": "ok", "qa": "ok"},
            )
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["counts"]["chunks"], 3)
            self.assertEqual(payload["failures"], [])
            self.assertTrue(report.path.name.startswith("ingest-"))
            self.assertEqual(report.path.suffix, ".json")

            gates = {gate.id: gate for gate in report.gates}
            self.assertEqual(
                set(gates),
                {
                    "coverage",
                    "locators",
                    "rights",
                    "empty",
                    "duplicate_text",
                    "index_sync",
                    "chunk_count",
                    "ocr_flags",
                    "failed_links",
                },
            )
            self.assertTrue(gates["coverage"].passed)
            self.assertTrue(gates["index_sync"].passed)
            self.assertIsNone(gates["chunk_count"].passed)
            self.assertEqual(
                sorted(path.name for path in (settings.data_dir / "chunks").glob("*.jsonl")),
                ["session-guide.jsonl", "slides-4.jsonl", "workbook.jsonl"],
            )

    def test_unchanged_inputs_are_skipped_on_the_second_run(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            settings = settings_for(root)
            write_corpus(settings.data_dir)
            embedder = FakeEmbedder()
            pipeline = Pipeline(settings, embedder, now=Clock())

            first = pipeline.run(stages=("chunk", "embed", "index", "qa"))
            first_calls = embedder.document_calls
            first_bytes = {
                path.name: path.read_bytes()
                for path in (settings.data_dir / "chunks").glob("*.jsonl")
            }
            second = pipeline.run(stages=("chunk", "embed", "index", "qa"))
            second_bytes = {
                path.name: path.read_bytes()
                for path in (settings.data_dir / "chunks").glob("*.jsonl")
            }

            self.assertEqual(embedder.document_calls, first_calls)
            self.assertEqual(first_bytes, second_bytes)
            self.assertNotEqual(first.path, second.path)
            self.assertEqual(
                {stage.name: stage.status for stage in second.stages},
                {"chunk": "skipped", "embed": "skipped", "index": "skipped", "qa": "ok"},
            )
            self.assertEqual(second.status, "ok")

    def test_one_bad_document_is_listed_and_does_not_block_the_rest(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            settings = settings_for(root)
            write_pdf(settings.source_dir / "good.pdf", "Session 1: Canopy Connections")
            (settings.source_dir / "bad.pdf").write_bytes(b"not a pdf")
            (settings.data_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "files": [
                            {"path": "good.pdf", "sha256": "good-hash", "kind": "pdf"},
                            {"path": "bad.pdf", "sha256": "bad-hash", "kind": "pdf"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            pipeline = Pipeline(settings, FakeEmbedder(), now=Clock())

            first = pipeline.run(stages=("extract",))

            self.assertEqual(first.status, "partial")
            self.assertEqual(
                [(failure.doc_id, failure.stage) for failure in first.failures],
                [("bad", "extract")],
            )
            self.assertTrue((settings.data_dir / "raw/good/pages.json").is_file())
            self.assertFalse((settings.data_dir / "raw/bad/pages.json").is_file())
            self.assertEqual(
                {document.doc_id: document.status for document in first.documents},
                {"good": "ok", "bad": "failed"},
            )

            write_pdf(settings.source_dir / "bad.pdf", "Session 2: Creature Creators")
            second = pipeline.run(stages=("extract",), resume=True)

            self.assertEqual(second.status, "ok")
            self.assertEqual(second.failures, [])
            self.assertTrue((settings.data_dir / "raw/bad/pages.json").is_file())
            self.assertEqual(
                {stage.name: stage.status for stage in second.stages},
                {"extract": "ok"},
            )

    def test_doc_filter_limits_chunking_and_indexing(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            settings = settings_for(root)
            write_corpus(settings.data_dir)
            pipeline = Pipeline(settings, FakeEmbedder(), now=Clock())

            report = pipeline.run(
                stages=("chunk", "embed", "index", "qa"),
                documents=["slides-4"],
            )

            self.assertEqual([document.doc_id for document in report.documents], ["slides-4"])
            self.assertEqual(report.counts["documents"], 1)
            self.assertEqual(report.counts["chunks"], 1)
            self.assertEqual(report.counts["vectors"], 1)
            self.assertEqual(
                [path.name for path in (settings.data_dir / "chunks").glob("*.jsonl")],
                ["slides-4.jsonl"],
            )
            self.assertTrue(all(gate.passed is not False for gate in report.gates))

            full = pipeline.run(stages=("chunk", "embed", "index", "qa"))

            self.assertEqual(full.counts["chunks"], 3)
            self.assertEqual(full.counts["vectors"], 3)
            self.assertEqual(full.status, "ok")

    def test_failed_qa_gate_returns_nonzero(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            settings = settings_for(root)
            write_corpus(settings.data_dir)
            pipeline = Pipeline(settings, FakeEmbedder(), now=Clock())
            pipeline.run(stages=("chunk",))

            chunk_path = settings.data_dir / "chunks" / "session-guide.jsonl"
            record = json.loads(chunk_path.read_text(encoding="utf-8").splitlines()[0])
            record["page"] = None
            record["rights_status"] = "unknown"
            chunk_path.write_text(json.dumps(record) + "\n", encoding="utf-8")

            report = pipeline.run(stages=("qa",))
            gates = {gate.id: gate for gate in report.gates}

            self.assertFalse(gates["locators"].passed)
            self.assertFalse(gates["rights"].passed)
            self.assertEqual(report.status, "partial")
            self.assertEqual(
                run_cli(
                    ["--stage", "qa", "--report"],
                    settings=settings,
                    embedder=FakeEmbedder(),
                ),
                1,
            )

    def test_cli_runs_requested_stages_and_returns_zero(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            settings = settings_for(root)
            write_corpus(settings.data_dir)

            code = run_cli(
                ["--stage", "chunk,embed,index,qa", "--report"],
                settings=settings,
                embedder=FakeEmbedder(),
            )

            self.assertEqual(code, 0)
            self.assertEqual(
                run_cli(["--stage", "not-a-stage"], settings=settings, embedder=FakeEmbedder()),
                2,
            )
            self.assertEqual(
                run_cli(["--doc", "nope"], settings=settings, embedder=FakeEmbedder()),
                2,
            )

    def test_manifest_plan_accounts_for_deferred_and_duplicate_sources(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            settings = settings_for(root)
            (settings.data_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "files": [
                            {
                                "path": "Session Material/bioglow-Team-Session-Guide.pdf",
                                "sha256": "a",
                                "kind": "pdf",
                            },
                            {
                                "path": (
                                    "Session Material/"
                                    "fll-explore-bioglow-multimedia-connections.pdf"
                                ),
                                "sha256": "b",
                                "kind": "pdf",
                            },
                            {
                                "path": "Team Resources/Supporting-Material-Index-Page.pdf",
                                "sha256": "c",
                                "kind": "pdf",
                                "duplicate_of": (
                                    "Session Material/"
                                    "fll-explore-bioglow-multimedia-connections.pdf"
                                ),
                            },
                            {
                                "path": (
                                    "Session Material/biglow-buidling-instrction-visual-1.pdf"
                                ),
                                "sha256": "d",
                                "kind": "pdf_scanned",
                            },
                            {
                                "path": "Videos/silde-1.mp4",
                                "sha256": "e",
                                "kind": "video",
                            },
                            {
                                "path": (
                                    "Team-Curricullum/Session-Slides/"
                                    "fll-explore-bioglow-session-slides-4.pptx"
                                ),
                                "sha256": "f",
                                "kind": "pptx",
                                "duplicate_of": "other.pptx",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            report = Pipeline(settings, FakeEmbedder(), now=Clock()).run(stages=())

            self.assertEqual(report.counts["manifest_files"], 6)
            self.assertEqual(report.counts["documents"], 2)
            self.assertEqual(
                {document.doc_id for document in report.documents},
                {"session-guide", "index-page"},
            )
            self.assertEqual(
                {item["doc_id"]: item["reason"] for item in report.skipped},
                {
                    "multimedia-connections": "duplicate_alias",
                    "build-visual-1": "deferred_scanned",
                    "silde-1": "deferred_transcript",
                    "slides-4": "duplicate_alias",
                },
            )
            self.assertEqual(report.status, "ok")


if __name__ == "__main__":
    unittest.main()
