"""Staged ingestion pipeline with per-document status and a coach-readable report."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from bioglow.config import Settings
from bioglow.index_projection import chunk_id_hash, project_chunks
from bioglow.ingest.chunk import CHUNKER_VERSION, chunk_all, normalize_text
from bioglow.ingest.embed import Embedder, FastEmbedEmbedder
from bioglow.ingest.pdf import (
    SKIP_REASONS,
    extract_pdf,
    should_skip,
)
from bioglow.ingest.pdf import (
    doc_id_for as pdf_doc_id,
)
from bioglow.ingest.pdf import (
    normalized_records as pdf_records,
)
from bioglow.ingest.pptx import (
    doc_id_for as pptx_doc_id,
)
from bioglow.ingest.pptx import (
    extract_pptx,
)
from bioglow.ingest.pptx import (
    normalized_records as pptx_records,
)
from bioglow.ingest.qa import evaluate_link_gates
from bioglow.ingest.xlsx import (
    doc_id_for as xlsx_doc_id,
)
from bioglow.ingest.xlsx import (
    extract_xlsx,
)
from bioglow.ingest.xlsx import (
    normalized_records as xlsx_records,
)
from bioglow.retrieval import Index, IndexStats

STAGES = ("extract", "chunk", "embed", "index", "qa")
ALLOWED_RIGHTS = {"provided", "first_lego", "article_snapshot", "metadata_only"}
LOCATOR_FIELDS = ("page", "slide", "step", "row", "sheet", "source_url")
SCHEMA_VERSION = "1"


@dataclass(frozen=True)
class ExtractorSpec:
    doc_id_for: Callable[[Path], str]
    extract: Callable[[Path, str, str], dict[str, Any]]
    records: Callable[[dict[str, Any]], list[dict[str, Any]]]
    filename: str


EXTRACTORS: dict[str, ExtractorSpec] = {
    "pdf": ExtractorSpec(pdf_doc_id, extract_pdf, pdf_records, "pages.json"),
    "pptx": ExtractorSpec(pptx_doc_id, extract_pptx, pptx_records, "slides.json"),
    "xlsx": ExtractorSpec(xlsx_doc_id, extract_xlsx, xlsx_records, "sheets.json"),
}


@dataclass(frozen=True)
class PlannedDocument:
    doc_id: str
    source_path: str
    sha256: str
    kind: str
    action: str
    reason: str | None = None
    tickets: tuple[str, ...] = ()


@dataclass(frozen=True)
class Failure:
    doc_id: str
    stage: str
    message: str


@dataclass(frozen=True)
class GateResult:
    id: str
    passed: bool | None
    detail: str


@dataclass
class StageReport:
    name: str
    status: str
    duration_ms: int
    documents: int
    skipped: int
    failures: int


@dataclass
class DocumentReport:
    doc_id: str
    source_path: str
    status: str
    chunks: int
    stages: dict[str, str] = field(default_factory=dict)


@dataclass
class RunReport:
    started_at: str
    finished_at: str
    status: str
    scope: dict[str, Any]
    counts: dict[str, int]
    stages: list[StageReport]
    documents: list[DocumentReport]
    gates: list[GateResult]
    failures: list[Failure]
    skipped: list[dict[str, Any]]
    flags: dict[str, list[Any]]
    path: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "status": self.status,
            "scope": self.scope,
            "counts": self.counts,
            "stages": [asdict(stage) for stage in self.stages],
            "documents": [asdict(document) for document in self.documents],
            "gates": [asdict(gate) for gate in self.gates],
            "failures": [asdict(failure) for failure in self.failures],
            "skipped": self.skipped,
            "flags": self.flags,
        }


@dataclass
class _Context:
    documents: list[PlannedDocument]
    reports: dict[str, DocumentReport]
    failures: list[Failure]
    full_corpus: bool
    index_stats: IndexStats | None = None
    index_ids: list[str] = field(default_factory=list)
    gates: list[GateResult] = field(default_factory=list)


class Pipeline:
    def __init__(
        self,
        settings: Settings,
        embedder: Embedder,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self.settings = settings
        self.embedder = embedder
        self.now = now or (lambda: datetime.now(UTC))
        self.raw_dir = settings.data_dir / "raw"
        self.chunks_dir = settings.data_dir / "chunks"
        self.reports_dir = settings.data_dir / "reports"
        self.status_dir = settings.data_dir / "status"
        self.cache_dir = settings.data_dir / "cache"
        self.manifest_path = settings.data_dir / "manifest.json"
        for path in (
            self.raw_dir,
            self.chunks_dir,
            self.reports_dir,
            self.status_dir,
            self.cache_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)
        self._index_obj: Index | None = None

    def run(
        self,
        *,
        stages: Sequence[str] = STAGES,
        documents: Sequence[str] | None = None,
        resume: bool = False,
    ) -> RunReport:
        started = self.now()
        requested = _normalize_stages(stages)
        plan, manifest_files = self._plan(documents)
        extractable = [document for document in plan if document.action == "extract"]
        reports = {
            document.doc_id: DocumentReport(
                doc_id=document.doc_id,
                source_path=document.source_path,
                status="ok",
                chunks=0,
            )
            for document in plan
        }
        context = _Context(
            documents=extractable,
            reports=reports,
            failures=[],
            full_corpus=documents is None,
        )

        stage_reports: list[StageReport] = []
        for stage in STAGES:
            if stage not in requested:
                continue
            begin = time.perf_counter()
            if stage == "extract":
                result = self._stage_extract(context, resume)
            elif stage == "chunk":
                result = self._stage_chunk(context, resume)
            elif stage == "embed":
                result = self._stage_embed(context, resume)
            elif stage == "index":
                result = self._stage_index(context, resume)
            else:
                result = self._stage_qa(context)
            result.duration_ms = int((time.perf_counter() - begin) * 1000)
            stage_reports.append(result)

        chunks = self._selected_chunks(extractable)
        for document in extractable:
            reports[document.doc_id].chunks = _count_chunks(
                self.chunks_dir / f"{document.doc_id}.jsonl"
            )
        skipped = [
            {
                "doc_id": document.doc_id,
                "source_path": document.source_path,
                "reason": document.reason,
                "tickets": list(document.tickets),
            }
            for document in plan
            if document.action == "skip"
        ]
        stats = context.index_stats
        counts = {
            "manifest_files": manifest_files,
            "documents": len(extractable),
            "chunks": len(chunks),
            "vectors": stats.vector_count if stats else 0,
            "fts_rows": stats.fts_count if stats else 0,
            "duplicate_vectors": stats.duplicate_vectors if stats else 0,
            "skipped": len(skipped),
            "failures": len(context.failures),
        }
        gates = context.gates if "qa" in requested else []
        gate_failed = any(gate.passed is False for gate in gates)
        stage_failed = any(stage.status == "failed" for stage in stage_reports)
        status = "ok"
        if context.failures or gate_failed:
            status = "failed" if stage_failed else "partial"
        report = RunReport(
            started_at=started.isoformat(timespec="seconds"),
            finished_at=self.now().isoformat(timespec="seconds"),
            status=status,
            scope={
                "stages": [stage.name for stage in stage_reports],
                "documents": [document.doc_id for document in extractable]
                if documents is not None
                else None,
            },
            counts=counts,
            stages=stage_reports,
            documents=[reports[document.doc_id] for document in extractable],
            gates=gates,
            failures=context.failures,
            skipped=skipped,
            flags={"ocr": [], "links": []},
        )
        report.path = self._write_report(report, started)
        return report

    def _plan(self, documents: Sequence[str] | None) -> tuple[list[PlannedDocument], int]:
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        entries = sorted(manifest.get("files", []), key=lambda entry: str(entry["path"]))
        planned: list[PlannedDocument] = []
        for entry in entries:
            source_path = str(entry["path"])
            kind = str(entry["kind"])
            path = self.settings.source_dir / source_path
            if kind == "pdf":
                if should_skip(path):
                    details = SKIP_REASONS.get(path.name, {"reason": "skipped"})
                    planned.append(
                        PlannedDocument(
                            doc_id=pdf_doc_id(path),
                            source_path=source_path,
                            sha256=str(entry["sha256"]),
                            kind=kind,
                            action="skip",
                            reason=str(details["reason"]),
                            tickets=tuple(str(ticket) for ticket in details.get("tickets", ())),
                        )
                    )
                else:
                    planned.append(self._extractable(path, entry))
            elif kind in {"pptx", "xlsx"}:
                if entry.get("duplicate_of"):
                    planned.append(self._skip(path, entry, "duplicate_alias"))
                else:
                    planned.append(self._extractable(path, entry))
            elif kind == "pdf_scanned":
                planned.append(
                    self._skip(path, entry, "deferred_scanned", ("T-008", "T-009"))
                )
            elif kind == "video":
                planned.append(self._skip(path, entry, "deferred_transcript", ("T-011",)))
            else:
                planned.append(self._skip(path, entry, "unsupported_kind"))

        if documents is not None:
            selected = set(documents)
            known = {document.doc_id for document in planned}
            unknown = selected - known
            if unknown:
                raise ValueError(f"unknown document(s): {', '.join(sorted(unknown))}")
            planned = [document for document in planned if document.doc_id in selected]
        return planned, len(entries)

    def _extractable(self, path: Path, entry: dict[str, Any]) -> PlannedDocument:
        kind = str(entry["kind"])
        return PlannedDocument(
            doc_id=EXTRACTORS[kind].doc_id_for(path),
            source_path=str(entry["path"]),
            sha256=str(entry["sha256"]),
            kind=kind,
            action="extract",
        )

    def _skip(
        self,
        path: Path,
        entry: dict[str, Any],
        reason: str,
        tickets: tuple[str, ...] = (),
    ) -> PlannedDocument:
        kind = str(entry["kind"])
        if kind in {"pdf", "pdf_scanned"}:
            doc_id = pdf_doc_id(path)
        elif kind in EXTRACTORS:
            doc_id = EXTRACTORS[kind].doc_id_for(path)
        else:
            doc_id = path.stem
        return PlannedDocument(
            doc_id=doc_id,
            source_path=str(entry["path"]),
            sha256=str(entry["sha256"]),
            kind=kind,
            action="skip",
            reason=reason,
            tickets=tickets,
        )

    def _stage_extract(self, context: _Context, resume: bool) -> StageReport:
        attempted = 0
        skipped = 0
        failures = 0
        for document in context.documents:
            spec = EXTRACTORS[document.kind]
            status = self._load_doc_status(document.doc_id)
            raw_file = self.raw_dir / document.doc_id / spec.filename
            if status.get("keys", {}).get("extract") == document.sha256 and raw_file.is_file():
                skipped += 1
                context.reports[document.doc_id].stages["extract"] = "skipped"
                continue
            attempted += 1
            try:
                source = self.settings.source_dir / document.source_path
                extracted = spec.extract(source, document.doc_id, document.source_path)
                raw_file.parent.mkdir(parents=True, exist_ok=True)
                raw_file.write_text(
                    json.dumps(extracted, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                records = spec.records(extracted)
                (raw_file.parent / "records.jsonl").write_text(
                    "".join(
                        json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
                        for record in records
                    ),
                    encoding="utf-8",
                )
                status.setdefault("stages", {})["extract"] = "ok"
                status.setdefault("keys", {})["extract"] = document.sha256
                status["doc_id"] = document.doc_id
                status["source_path"] = document.source_path
                self._save_doc_status(document.doc_id, status)
                context.reports[document.doc_id].stages["extract"] = "ok"
            except Exception as exc:  # one bad document must not stop the rest
                failures += 1
                context.reports[document.doc_id].status = "failed"
                context.reports[document.doc_id].stages["extract"] = "failed"
                context.failures.append(Failure(document.doc_id, "extract", str(exc)))
                status.setdefault("stages", {})["extract"] = "failed"
                self._save_doc_status(document.doc_id, status)
        return StageReport(
            "extract",
            _stage_status(attempted, failures, skipped),
            0,
            len(context.documents),
            skipped,
            failures,
        )

    def _stage_chunk(self, context: _Context, resume: bool) -> StageReport:
        attempted = 0
        skipped = 0
        failures = 0
        for document in context.documents:
            status = self._load_doc_status(document.doc_id)
            key = f"{document.sha256}:{CHUNKER_VERSION}"
            chunk_file = self.chunks_dir / f"{document.doc_id}.jsonl"
            if status.get("keys", {}).get("chunk") == key and chunk_file.is_file():
                skipped += 1
                context.reports[document.doc_id].stages["chunk"] = "skipped"
                continue
            spec = EXTRACTORS[document.kind]
            if not (self.raw_dir / document.doc_id / spec.filename).is_file():
                failures += 1
                context.reports[document.doc_id].status = "failed"
                context.reports[document.doc_id].stages["chunk"] = "failed"
                context.failures.append(
                    Failure(document.doc_id, "chunk", "raw extraction is missing")
                )
                continue
            attempted += 1
            try:
                summaries = chunk_all(
                    self.raw_dir,
                    self.chunks_dir,
                    self.manifest_path,
                    doc_ids=[document.doc_id],
                )
                summary = next(
                    (item for item in summaries if item["doc_id"] == document.doc_id),
                    {"chunks": 0, "duplicates_skipped": 0},
                )
                status.setdefault("stages", {})["chunk"] = "ok"
                status.setdefault("keys", {})["chunk"] = key
                self._save_doc_status(document.doc_id, status)
                context.reports[document.doc_id].stages["chunk"] = "ok"
                context.reports[document.doc_id].chunks = int(summary["chunks"])
            except Exception as exc:
                failures += 1
                context.reports[document.doc_id].status = "failed"
                context.reports[document.doc_id].stages["chunk"] = "failed"
                context.failures.append(Failure(document.doc_id, "chunk", str(exc)))
                status.setdefault("stages", {})["chunk"] = "failed"
                self._save_doc_status(document.doc_id, status)
        return StageReport(
            "chunk",
            _stage_status(attempted, failures, skipped),
            0,
            len(context.documents),
            skipped,
            failures,
        )

    def _stage_embed(self, context: _Context, resume: bool) -> StageReport:
        chunks = self._selected_chunks(context.documents)
        if not chunks:
            return StageReport(
                "embed", "skipped", 0, len(context.documents), len(context.documents), 0
            )
        digest = self._digest(context.documents)
        ids = [str(chunk["chunk_id"]) for chunk in chunks]
        if self._load_cache(digest, ids) is not None:
            for document in context.documents:
                context.reports[document.doc_id].stages["embed"] = "skipped"
            return StageReport(
                "embed", "skipped", 0, len(context.documents), len(context.documents), 0
            )
        try:
            vectors = self.embedder.embed_documents([str(chunk["text"]) for chunk in chunks])
            self._write_cache(digest, ids, vectors)
            for document in context.documents:
                status = self._load_doc_status(document.doc_id)
                status.setdefault("stages", {})["embed"] = "ok"
                status.setdefault("keys", {})["embed"] = self._doc_key(document)
                self._save_doc_status(document.doc_id, status)
                context.reports[document.doc_id].stages["embed"] = "ok"
        except Exception as exc:
            context.failures.append(Failure("*", "embed", str(exc)))
            return StageReport("embed", "failed", 0, len(context.documents), 0, 1)
        return StageReport("embed", "ok", 0, len(context.documents), 0, 0)

    def _stage_index(self, context: _Context, resume: bool) -> StageReport:
        chunks = project_chunks(self._selected_chunks(context.documents))
        if not chunks:
            context.failures.append(Failure("*", "index", "no chunks to index"))
            return StageReport("index", "failed", 0, len(context.documents), 0, 1)
        digest = self._digest(context.documents)
        status = self._load_index_status()
        if (
            status.get("digest") == digest
            and status.get("embedding_model") == self.embedder.model_name
            and status.get("chunks") == len(chunks)
        ):
            context.index_stats = IndexStats(
                chunks=int(status["chunks"]),
                vector_count=int(status["vector_count"]),
                fts_count=int(status["fts_count"]),
                duplicate_vectors=int(status["duplicate_vectors"]),
                embedding_model=str(status["embedding_model"]),
            )
            context.index_ids = list(status.get("ids", []))
            for document in context.documents:
                context.reports[document.doc_id].stages["index"] = "skipped"
            return StageReport(
                "index", "skipped", 0, len(context.documents), len(context.documents), 0
            )

        ids = [str(chunk["chunk_id"]) for chunk in chunks]
        vectors = self._load_cache(digest, ids)
        index = self._index()
        try:
            if context.full_corpus:
                stats = index.rebuild(chunks, embeddings=vectors)
            else:
                stats = index.build(chunks, embeddings=vectors)
            context.index_stats = stats
            context.index_ids = index.chunk_ids()
            self._save_index_status(
                {
                    "digest": digest,
                    "embedding_model": self.embedder.model_name,
                    "chunks": stats.chunks,
                    "vector_count": stats.vector_count,
                    "fts_count": stats.fts_count,
                    "duplicate_vectors": stats.duplicate_vectors,
                    "ids": context.index_ids,
                    "chunk_id_hash": chunk_id_hash(context.index_ids),
                }
            )
            for document in context.documents:
                doc_status = self._load_doc_status(document.doc_id)
                doc_status.setdefault("stages", {})["index"] = "ok"
                doc_status.setdefault("keys", {})["index"] = self._doc_key(document)
                self._save_doc_status(document.doc_id, doc_status)
                context.reports[document.doc_id].stages["index"] = "ok"
        except Exception as exc:
            context.failures.append(Failure("*", "index", str(exc)))
            return StageReport("index", "failed", 0, len(context.documents), 0, 1)
        return StageReport("index", "ok", 0, len(context.documents), 0, 0)

    def _stage_qa(self, context: _Context) -> StageReport:
        context.gates = self._gates(context, self._selected_chunks(context.documents))
        return StageReport("qa", "ok", 0, len(context.documents), 0, 0)

    def _gates(self, context: _Context, chunks: list[dict[str, Any]]) -> list[GateResult]:
        total = len(chunks)
        gates: list[GateResult] = []

        missing_coverage = [
            document.doc_id
            for document in context.documents
            if _count_chunks(self.chunks_dir / f"{document.doc_id}.jsonl") == 0
        ]
        gates.append(
            GateResult(
                "coverage",
                not missing_coverage,
                "all documents have chunks"
                if not missing_coverage
                else f"no chunks for: {', '.join(missing_coverage)}",
            )
        )

        missing_locators = [
            str(chunk["chunk_id"])
            for chunk in chunks
            if not any(chunk.get(field) is not None for field in LOCATOR_FIELDS)
        ]
        gates.append(
            GateResult(
                "locators",
                not missing_locators,
                "every chunk has a locator"
                if not missing_locators
                else f"{len(missing_locators)} chunk(s) lack a locator",
            )
        )

        bad_rights = [
            str(chunk["chunk_id"])
            for chunk in chunks
            if str(chunk.get("rights_status", "")) not in ALLOWED_RIGHTS
        ]
        gates.append(
            GateResult(
                "rights",
                not bad_rights,
                "every chunk has a rights status"
                if not bad_rights
                else f"{len(bad_rights)} chunk(s) lack a rights status",
            )
        )

        empty = [
            str(chunk["chunk_id"])
            for chunk in chunks
            if not str(chunk.get("text", "")).strip()
        ]
        gates.append(
            GateResult(
                "empty",
                not empty,
                "no empty chunks" if not empty else f"{len(empty)} empty chunk(s)",
            )
        )

        texts = [normalize_text(str(chunk.get("text", ""))).lower() for chunk in chunks]
        duplicates = len(texts) - len(set(texts))
        ratio = duplicates / total if total else 0.0
        gates.append(
            GateResult(
                "duplicate_text",
                ratio < 0.01,
                f"{duplicates} duplicate(s) of {total} ({ratio:.1%})",
            )
        )

        if context.index_stats is None:
            gates.append(GateResult("index_sync", None, "index was not built in this run"))
        else:
            selected_ids = {str(chunk["chunk_id"]) for chunk in chunks}
            stored_ids = set(context.index_ids)
            if context.full_corpus:
                synced = selected_ids == stored_ids
                detail = f"{len(stored_ids)} indexed ID(s)"
            else:
                synced = selected_ids <= stored_ids
                detail = f"{len(selected_ids)} selected ID(s) in {len(stored_ids)} indexed"
            synced = synced and context.index_stats.duplicate_vectors == 0
            gates.append(GateResult("index_sync", synced, detail))

        if 1000 <= total <= 2000:
            gates.append(GateResult("chunk_count", True, f"{total} chunks"))
        else:
            gates.append(
                GateResult(
                    "chunk_count",
                    None,
                    f"{total} chunks (target 1,000-2,000 after M2)",
                )
            )

        gates.append(GateResult("ocr_flags", None, "OCR worker not implemented until T-008"))
        links_path = self.chunks_dir.parent / "raw" / "links" / "links.jsonl"
        if links_path.is_file():
            link_records = [
                json.loads(line)
                for line in links_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            link_chunks = [
                json.loads(line)
                for path in sorted(self.chunks_dir.glob("link-*.jsonl"))
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            failed = [
                record for record in link_records if record.get("status") == "failed"
            ]
            gates.append(
                GateResult(
                    "failed_links",
                    not failed,
                    f"{len(failed)} failed, {len(link_records)} recorded link statuses",
                )
            )
            gates.extend(
                GateResult(gate.id, gate.passed, gate.detail)
                for gate in evaluate_link_gates(link_records, link_chunks).gates
            )
        else:
            gates.append(
                GateResult("failed_links", None, "link snapshot has not been generated")
            )
        return gates

    def _selected_chunks(self, documents: Sequence[PlannedDocument]) -> list[dict[str, Any]]:
        chunks: list[dict[str, Any]] = []
        for document in sorted(documents, key=lambda item: item.doc_id):
            path = self.chunks_dir / f"{document.doc_id}.jsonl"
            if not path.is_file():
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    chunks.append(json.loads(line))
        return chunks

    def _digest(self, documents: Sequence[PlannedDocument]) -> str:
        digest = hashlib.sha256()
        digest.update(self.embedder.model_name.encode("utf-8"))
        for document in sorted(documents, key=lambda item: item.doc_id):
            path = self.chunks_dir / f"{document.doc_id}.jsonl"
            if path.is_file():
                digest.update(path.name.encode("utf-8"))
                digest.update(path.read_bytes())
        return digest.hexdigest()

    def _doc_key(self, document: PlannedDocument) -> str:
        return f"{document.sha256}:{CHUNKER_VERSION}:{self.embedder.model_name}"

    def _cache_path(self, digest: str) -> Path:
        return self.cache_dir / f"embeddings-{digest[:16]}.json"

    def _load_cache(self, digest: str, ids: list[str]) -> list[list[float]] | None:
        path = self._cache_path(digest)
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
        if payload.get("model") != self.embedder.model_name or payload.get("ids") != ids:
            return None
        vectors = payload.get("vectors")
        if not isinstance(vectors, list) or len(vectors) != len(ids):
            return None
        return [[float(value) for value in vector] for vector in vectors]

    def _write_cache(self, digest: str, ids: list[str], vectors: list[list[float]]) -> None:
        self._cache_path(digest).write_text(
            json.dumps(
                {
                    "model": self.embedder.model_name,
                    "digest": digest,
                    "ids": ids,
                    "vectors": vectors,
                }
            ),
            encoding="utf-8",
        )

    def _load_doc_status(self, doc_id: str) -> dict[str, Any]:
        path = self.raw_dir / doc_id / "status.json"
        if not path.is_file():
            return {"doc_id": doc_id, "stages": {}, "keys": {}}
        try:
            return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            return {"doc_id": doc_id, "stages": {}, "keys": {}}

    def _save_doc_status(self, doc_id: str, status: dict[str, Any]) -> None:
        path = self.raw_dir / doc_id / "status.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        status["updated_at"] = self.now().isoformat(timespec="seconds")
        path.write_text(
            json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    def _load_index_status(self) -> dict[str, Any]:
        path = self.status_dir / "index.json"
        if not path.is_file():
            return {}
        try:
            return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            return {}

    def _save_index_status(self, status: dict[str, Any]) -> None:
        status["updated_at"] = self.now().isoformat(timespec="seconds")
        (self.status_dir / "index.json").write_text(
            json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    def _index(self) -> Index:
        if self._index_obj is None:
            self._index_obj = Index(
                db_path=self.settings.db_path,
                chroma_dir=self.settings.chroma_dir,
                embedder=self.embedder,
            )
        return self._index_obj

    def _write_report(self, report: RunReport, started: datetime) -> Path:
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        path = self.reports_dir / f"ingest-{started.strftime('%Y%m%dT%H%M%SZ')}.json"
        path.write_text(
            json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return path


def _normalize_stages(stages: Sequence[str] | str) -> tuple[str, ...]:
    parts = stages.split(",") if isinstance(stages, str) else list(stages)
    cleaned = [part.strip() for part in parts if part.strip()]
    if "all" in cleaned:
        return STAGES
    unknown = [part for part in cleaned if part not in STAGES]
    if unknown:
        raise ValueError(f"unknown stage(s): {', '.join(unknown)}")
    return tuple(dict.fromkeys(cleaned))


def _stage_status(attempted: int, failures: int, skipped: int) -> str:
    if failures == 0:
        return "skipped" if attempted == 0 and skipped > 0 else "ok"
    return "failed" if failures >= attempted else "partial"


def _count_chunks(path: Path) -> int:
    if not path.is_file():
        return 0
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def run_cli(
    argv: Sequence[str] | None = None,
    *,
    settings: Settings | None = None,
    embedder: Embedder | None = None,
) -> int:
    parser = argparse.ArgumentParser(description="Run BIOGLOW ingestion stages.")
    parser.add_argument("--stage", default="all", help="all or comma-separated stages")
    parser.add_argument("--doc", default=None, help="comma-separated document IDs")
    parser.add_argument("--resume", action="store_true", help="continue a previous run")
    parser.add_argument(
        "--report",
        action="store_true",
        help="write the JSON report (always on; accepted for the documented command)",
    )
    args = parser.parse_args(argv)

    try:
        stages = _normalize_stages(args.stage)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    documents = (
        [item.strip() for item in args.doc.split(",") if item.strip()] if args.doc else None
    )
    pipeline = Pipeline(settings or Settings.from_env(), embedder or FastEmbedEmbedder())
    try:
        report = pipeline.run(stages=stages, documents=documents, resume=args.resume)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(
        f"ingest {report.status}: {report.counts['chunks']} chunks, "
        f"{report.counts['vectors']} vectors, {len(report.failures)} failures"
    )
    print(f"report: {report.path}")
    for failure in report.failures:
        print(f"  {failure.doc_id} [{failure.stage}]: {failure.message}", file=sys.stderr)
    return 0 if report.status == "ok" else 1
