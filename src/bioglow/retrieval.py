"""Vector and lexical indexes for BIOGLOW chunks.

Chroma holds the embeddings; SQLite FTS5 mirrors the same chunk IDs for BM25
search. Both are built from the same normalized chunk records and share the
``chunk_id`` key.
"""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from bioglow.ingest.embed import Embedder

COLLECTION_NAME = "bioglow_v1"
FTS_TABLE = "chunk_fts"

# Spec 0002 §6 fields stored as Chroma metadata. ``text`` lives in the Chroma
# document and FTS text column, not in metadata. ``bbox`` is JSON text because
# Chroma only accepts scalar metadata values.
METADATA_FIELDS = (
    "chunk_id",
    "doc_id",
    "source_path",
    "source_url",
    "doc_type",
    "title",
    "session",
    "page",
    "slide",
    "step",
    "row",
    "sheet",
    "bbox",
    "crop_path",
    "age_band",
    "visibility",
    "rights_status",
    "approved",
    "retrieved_at",
    "sha256",
    "embedding_model",
    "chunker_version",
    "selection_rationale_ids",
    "selection_function_claim_ids",
    "selection_outcome_ids",
    "selection_session_ids",
    "selection_review_states",
    "selection_evidence_locators",
)


@dataclass(frozen=True)
class IndexFilters:
    session: int | None = None
    visibility: str | None = None


@dataclass(frozen=True)
class IndexHit:
    chunk_id: str
    score: float
    metadata: dict[str, Any]


@dataclass(frozen=True)
class IndexStats:
    chunks: int
    vector_count: int
    fts_count: int
    duplicate_vectors: int
    embedding_model: str


class Index:
    """Build and query the Chroma + FTS5 pair."""

    def __init__(
        self,
        *,
        db_path: Path,
        chroma_dir: Path,
        embedder: Embedder,
        collection: str = COLLECTION_NAME,
    ) -> None:
        self.db_path = Path(db_path)
        self.chroma_dir = Path(chroma_dir)
        self.embedder = embedder
        self.collection_name = collection
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(self.chroma_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )

    def build(
        self,
        chunks: Iterable[dict[str, Any]],
        *,
        embeddings: Sequence[Sequence[float]] | None = None,
    ) -> IndexStats:
        records = list(chunks)
        self._validate(records)
        self._ensure_fts()
        if not records:
            return IndexStats(
                chunks=0,
                vector_count=0,
                fts_count=0,
                duplicate_vectors=0,
                embedding_model=self.embedder.model_name,
            )
        collection = self._collection()
        texts = [str(record["text"]) for record in records]
        vectors = (
            [[float(value) for value in vector] for vector in embeddings]
            if embeddings is not None
            else self.embedder.embed_documents(texts)
        )
        if len(vectors) != len(records):
            raise ValueError("embedder returned a different number of vectors than chunks")

        collection.upsert(
            ids=[str(record["chunk_id"]) for record in records],
            documents=texts,
            metadatas=[_chroma_metadata(record) for record in records],
            embeddings=vectors,
        )
        with self._db() as connection:
            connection.executemany(
                f"DELETE FROM {FTS_TABLE} WHERE chunk_id = ?",
                [(str(record["chunk_id"]),) for record in records],
            )
            connection.executemany(
                f"INSERT INTO {FTS_TABLE} "
                "(chunk_id, doc_id, session, visibility, approved, age_band, text) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [_fts_row(record) for record in records],
            )
        return IndexStats(
            chunks=len(records),
            vector_count=collection.count(),
            fts_count=self._fts_count(),
            duplicate_vectors=_duplicate_vectors(vectors),
            embedding_model=self.embedder.model_name,
        )

    def rebuild(
        self,
        chunks: Iterable[dict[str, Any]],
        *,
        embeddings: Sequence[Sequence[float]] | None = None,
    ) -> IndexStats:
        """Discard both indexes and build them again from the given chunks."""
        if self.collection_name in {item.name for item in self._client.list_collections()}:
            self._client.delete_collection(self.collection_name)
        with self._db() as connection:
            connection.execute(f"DROP TABLE IF EXISTS {FTS_TABLE}")
        return self.build(chunks, embeddings=embeddings)

    def chunk_ids(self) -> list[str]:
        """Return the shared IDs, failing loudly if the two indexes drift."""
        with self._db() as connection:
            rows = connection.execute(f"SELECT chunk_id FROM {FTS_TABLE}")
            lexical = {str(row[0]) for row in rows}
        vector = set(self._collection().get(include=[])["ids"])
        if lexical != vector:
            raise RuntimeError(
                f"index drift: {len(lexical - vector)} chunk(s) only in FTS, "
                f"{len(vector - lexical)} only in Chroma"
            )
        return sorted(lexical)

    def vector_search(
        self,
        query: str,
        *,
        limit: int = 20,
        filters: IndexFilters | None = None,
    ) -> list[IndexHit]:
        collection = self._collection()
        if collection.count() == 0:
            return []
        result = collection.query(
            query_embeddings=[self.embedder.embed_query(query)],
            n_results=limit,
            where=_chroma_where(filters or IndexFilters()),
            include=["metadatas", "distances"],
        )
        hits: list[IndexHit] = []
        for chunk_id, distance, metadata in zip(
            result["ids"][0],
            result["distances"][0],
            result["metadatas"][0],
            strict=True,
        ):
            hits.append(
                IndexHit(
                    chunk_id=str(chunk_id),
                    score=1.0 - float(distance),
                    metadata=dict(metadata or {}),
                )
            )
        return hits

    def fts_search(
        self,
        query: str,
        *,
        limit: int = 20,
        filters: IndexFilters | None = None,
    ) -> list[IndexHit]:
        match = _fts_match(query)
        if match is None:
            return []
        filters = filters or IndexFilters()
        clauses = [f"{FTS_TABLE} MATCH ?"]
        parameters: list[Any] = [match]
        if filters.session is not None:
            clauses.append("session = ?")
            parameters.append(str(filters.session))
        if filters.visibility is not None:
            clauses.append("visibility = ?")
            parameters.append(filters.visibility)
        parameters.append(limit)
        sql = (
            f"SELECT chunk_id, doc_id, session, visibility, approved, age_band, "
            f"bm25({FTS_TABLE}) AS rank FROM {FTS_TABLE} "
            f"WHERE {' AND '.join(clauses)} ORDER BY rank LIMIT ?"
        )
        with self._db() as connection:
            rows = connection.execute(sql, parameters).fetchall()
        return [
            IndexHit(chunk_id=str(row[0]), score=-float(row[6]), metadata=_fts_metadata(row))
            for row in rows
        ]

    @contextlib.contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _collection(self) -> Any:
        return self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def _ensure_fts(self) -> None:
        with self._db() as connection:
            connection.execute(
                f"CREATE VIRTUAL TABLE IF NOT EXISTS {FTS_TABLE} USING fts5("
                "chunk_id UNINDEXED, doc_id UNINDEXED, session UNINDEXED, "
                "visibility UNINDEXED, approved UNINDEXED, age_band UNINDEXED, text)"
            )

    def _fts_count(self) -> int:
        with self._db() as connection:
            row = connection.execute(f"SELECT COUNT(*) FROM {FTS_TABLE}").fetchone()
        return int(row[0]) if row else 0

    @staticmethod
    def _validate(records: list[dict[str, Any]]) -> None:
        ids = [str(record["chunk_id"]) for record in records]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate chunk_id in index input")
        if any(not str(record.get("text", "")).strip() for record in records):
            raise ValueError("cannot index an empty chunk")


def _chroma_metadata(record: dict[str, Any]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    for field in METADATA_FIELDS:
        value = record.get(field)
        if value is None:
            continue
        if isinstance(value, (list, dict)):
            metadata[field] = json.dumps(value, sort_keys=True)
        elif isinstance(value, (str, int, float, bool)):
            metadata[field] = value
        else:
            metadata[field] = str(value)
    return metadata


def _fts_row(record: dict[str, Any]) -> tuple[str, str, str, str, str, str, str]:
    return (
        str(record["chunk_id"]),
        str(record["doc_id"]),
        "" if record.get("session") is None else str(record["session"]),
        str(record["visibility"]),
        "1" if record.get("approved") else "0",
        str(record["age_band"]),
        str(record["text"]),
    )


def _chroma_where(filters: IndexFilters) -> dict[str, Any] | None:
    clauses: list[dict[str, Any]] = []
    if filters.session is not None:
        clauses.append({"session": filters.session})
    if filters.visibility is not None:
        clauses.append({"visibility": filters.visibility})
    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def _fts_metadata(row: tuple[Any, ...]) -> dict[str, Any]:
    """Restore the scalar types FTS5 stores as text."""
    session = row[2]
    return {
        "chunk_id": str(row[0]),
        "doc_id": str(row[1]),
        "session": int(session) if session not in (None, "") else None,
        "visibility": str(row[3]),
        "approved": str(row[4]) == "1",
        "age_band": str(row[5]),
    }


def _fts_match(query: str) -> str | None:
    """Turn free text into safe FTS5 terms; punctuation never reaches syntax."""
    terms = re.findall(r"[A-Za-z0-9]+", query)
    if not terms:
        return None
    return " OR ".join(f'"{term}"' for term in terms)


def _duplicate_vectors(embeddings: list[list[float]]) -> int:
    seen: set[tuple[float, ...]] = set()
    duplicates = 0
    for embedding in embeddings:
        key = tuple(float(value) for value in embedding)
        if key in seen:
            duplicates += 1
        else:
            seen.add(key)
    return duplicates
